from __future__ import annotations

import hashlib
import logging
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, VerifyMismatchError
from postgrest import APIError
from supabase import Client

from ...core.config import get_settings
from ...core.database import get_supabase_client

logger = logging.getLogger(__name__)

SECURITY_ALERT_LOGIN_FAIL_BURST_IP = "SECURITY_ALERT_LOGIN_FAIL_BURST_IP"
SECURITY_ALERT_LOGIN_FAIL_BURST_ACCOUNT = "SECURITY_ALERT_LOGIN_FAIL_BURST_ACCOUNT"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def _hash_session_token(session_token: str) -> str:
    return hashlib.sha256(session_token.encode("utf-8")).hexdigest()


def _hash_action_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _hash_identifier(value: str) -> str:
    cleaned = (value or "").strip().lower()
    if not cleaned:
        return ""
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()


def _is_duplicate_error(exc: Exception) -> bool:
    if isinstance(exc, APIError):
        code = getattr(exc, "code", "")
        if code == "23505":
            return True
        message = str(exc).lower()
        return "duplicate key value violates unique constraint" in message
    return False


def _parse_datetime(value: Any) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        try:
            normalized = value.replace("Z", "+00:00")
            parsed = datetime.fromisoformat(normalized)
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    return None


@dataclass(slots=True)
class AuthSession:
    token: str
    expires_at: datetime


class AuthError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class AuthService:
    def __init__(self, client: Optional[Client] = None) -> None:
        self._client = client
        self._settings = get_settings()
        self._hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2, hash_len=32, salt_len=16)

    @property
    def client(self) -> Client:
        if self._client is None:
            self._client = get_supabase_client()
        return self._client

    @property
    def session_ttl(self) -> timedelta:
        ttl_hours = max(1, int(self._settings.AUTH_SESSION_TTL_HOURS))
        return timedelta(hours=ttl_hours)

    @property
    def verify_token_ttl_minutes(self) -> int:
        return max(5, int(self._settings.AUTH_VERIFY_TOKEN_TTL_MINUTES))

    @property
    def reset_token_ttl_minutes(self) -> int:
        return max(5, int(self._settings.AUTH_RESET_TOKEN_TTL_MINUTES))

    @property
    def security_alert_window_minutes(self) -> int:
        return max(1, int(self._settings.AUTH_SECURITY_ALERT_WINDOW_MINUTES))

    @property
    def security_alert_fail_threshold(self) -> int:
        return max(3, int(self._settings.AUTH_SECURITY_ALERT_LOGIN_FAIL_THRESHOLD))

    def create_local_guest(self, *, ip: str | None, user_agent: str | None) -> tuple[dict[str, Any], AuthSession]:
        settings = self._settings
        if not (settings.AUTH_LOCAL_GUEST_ENABLED and settings.APP_ENV.lower() == "development" and settings.DATABASE_BACKEND == "sqlite"):
            raise AuthError("Guest entry is unavailable.", status_code=404)
        user = self._execute(
            self.client.table("app_users").insert({
                "name": "Guest", "email": None, "email_verified": False,
                "is_guest": True, "last_login_at": _utcnow().isoformat(),
            }), context="guest_insert_user",
        ).data[0]
        try:
            session = self._create_session(user["id"], ip=ip, user_agent=user_agent)
        except Exception:
            self._execute(self.client.table("app_users").delete().eq("id", user["id"]), context="guest_rollback_user")
            raise
        self._log_event(user_id=user["id"], event="GUEST_SESSION_CREATED", metadata={"provider": "local_guest"})
        return user, session

    def register_password(self, email: str, password: str, name: str, *, ip: str | None, user_agent: str | None) -> tuple[dict[str, Any], AuthSession]:
        normalized_email = _normalize_email(email)
        if not normalized_email:
            raise AuthError("Email is required.", status_code=422)

        existing = self._get_user_by_email(normalized_email)
        if existing is not None:
            raise AuthError("An account with this email already exists.", status_code=409)

        password_hash = self._hasher.hash(password)
        user_payload = {
            "email": normalized_email,
            "email_verified": False,
            "name": (name or "").strip() or None,
        }

        try:
            user = self._execute(
                self.client.table("app_users").insert(user_payload),
                context="register_insert_user",
            ).data[0]
        except Exception as exc:
            if _is_duplicate_error(exc):
                raise AuthError("An account with this email already exists.", status_code=409) from exc
            logger.exception("register_password failed creating user")
            raise AuthError("Failed to create account.", status_code=500) from exc

        user_id = user.get("id")
        try:
            self._execute(
                self.client.table("auth_identities").insert(
                    {
                        "user_id": user_id,
                        "provider": "password",
                        "provider_user_id": normalized_email,
                        "password_hash": password_hash,
                    }
                ),
                context="register_insert_identity",
            )
        except Exception as exc:
            # Roll back orphan user created just above.
            try:
                self._execute(
                    self.client.table("app_users").delete().eq("id", user_id),
                    context="register_rollback_user",
                )
            except Exception:
                logger.warning("register_password rollback failed for user_id=%s", user_id)

            if _is_duplicate_error(exc):
                raise AuthError("An account with this email already exists.", status_code=409) from exc
            logger.exception("register_password failed creating identity")
            raise AuthError("Failed to create account.", status_code=500) from exc

        self._touch_last_login(user_id)
        refreshed_user = self._get_user_by_id(user_id) or user
        session = self._create_session(user_id, ip=ip, user_agent=user_agent)
        self._log_event(user_id=user_id, event="REGISTER_SUCCESS", metadata={"provider": "password"})
        return refreshed_user, session

    def login_password(self, email: str, password: str, *, ip: str | None, user_agent: str | None) -> tuple[dict[str, Any], AuthSession]:
        normalized_email = _normalize_email(email)
        generic_error = AuthError("Invalid email or password.", status_code=401)

        user = self._get_user_by_email(normalized_email)
        if user is None:
            self._log_event(
                user_id=None,
                event="LOGIN_FAIL",
                metadata={
                    "reason": "user_not_found",
                    "provider": "password",
                    "ip": ip,
                    "email_hash": _hash_identifier(normalized_email),
                },
            )
            raise generic_error

        identity_rows = (
            self._execute(
                self.client.table("auth_identities")
                .select("*")
                .eq("provider", "password")
                .eq("user_id", user["id"])
                .limit(1),
                context="login_get_password_identity",
            ).data
        )
        if not identity_rows:
            self._log_event(
                user_id=user["id"],
                event="LOGIN_FAIL",
                metadata={
                    "reason": "password_identity_missing",
                    "provider": "password",
                    "ip": ip,
                    "email_hash": _hash_identifier(normalized_email),
                },
            )
            raise generic_error

        identity = identity_rows[0]
        password_hash = identity.get("password_hash") or ""
        try:
            self._hasher.verify(password_hash, password)
        except VerifyMismatchError as exc:
            self._log_event(
                user_id=user["id"],
                event="LOGIN_FAIL",
                metadata={
                    "reason": "password_mismatch",
                    "provider": "password",
                    "ip": ip,
                    "email_hash": _hash_identifier(normalized_email),
                },
            )
            raise generic_error from exc
        except Argon2Error as exc:
            logger.exception("Password hash verify failed unexpectedly")
            raise AuthError("Unable to verify credentials.", status_code=500) from exc

        if self._hasher.check_needs_rehash(password_hash):
            try:
                new_hash = self._hasher.hash(password)
                self._execute(
                    self.client.table("auth_identities").update({"password_hash": new_hash}).eq("id", identity["id"]),
                    context="login_rehash_password",
                )
            except Exception:
                logger.warning("Password rehash update failed for identity_id=%s", identity.get("id"))

        self._touch_last_login(user["id"])
        refreshed_user = self._get_user_by_id(user["id"]) or user
        session = self._create_session(user["id"], ip=ip, user_agent=user_agent)
        self._log_event(user_id=user["id"], event="LOGIN_SUCCESS", metadata={"provider": "password", "ip": ip})
        return refreshed_user, session

    def login_google_from_id_token(self, raw_id_token: str, *, ip: str | None, user_agent: str | None) -> tuple[dict[str, Any], AuthSession]:
        try:
            claims = self._verify_google_id_token(raw_id_token)
        except AuthError:
            self._log_event(
                user_id=None,
                event="LOGIN_FAIL",
                metadata={"reason": "google_token_invalid", "provider": "google", "ip": ip},
            )
            raise

        sub = str(claims.get("sub") or "").strip()
        if not sub:
            self._log_event(
                user_id=None,
                event="LOGIN_FAIL",
                metadata={"reason": "google_sub_missing", "provider": "google", "ip": ip},
            )
            raise AuthError("Invalid Google token payload.", status_code=401)

        email = _normalize_email(claims.get("email") or "")
        email_verified = bool(claims.get("email_verified"))
        name = (claims.get("name") or "").strip() or None
        avatar_url = (claims.get("picture") or "").strip() or None

        identity = self._get_identity(provider="google", provider_user_id=sub)
        user: dict[str, Any] | None = None

        if identity is not None:
            user = self._get_user_by_id(identity["user_id"])

        if user is None and email and email_verified:
            # Auto-link verified emails to existing account.
            user = self._get_user_by_email(email)

        if user is None:
            user_payload = {
                "email": email or None,
                "email_verified": email_verified,
                "name": name,
                "avatar_url": avatar_url,
            }
            try:
                user = self._execute(
                    self.client.table("app_users").insert(user_payload),
                    context="google_insert_user",
                ).data[0]
            except Exception as exc:
                if _is_duplicate_error(exc) and email:
                    # Race-safe retry for existing account.
                    user = self._get_user_by_email(email)
                if user is None:
                    logger.exception("google login failed creating user")
                    raise AuthError("Failed to create account.", status_code=500) from exc

        if identity is None:
            try:
                self._execute(
                    self.client.table("auth_identities").insert(
                        {
                            "user_id": user["id"],
                            "provider": "google",
                            "provider_user_id": sub,
                        }
                    ),
                    context="google_insert_identity",
                )
            except Exception as exc:
                if not _is_duplicate_error(exc):
                    logger.exception("google login failed creating identity")
                    raise AuthError("Failed to create account identity.", status_code=500) from exc
                identity = self._get_identity(provider="google", provider_user_id=sub)
                if identity is None:
                    raise AuthError("Failed to create account identity.", status_code=500) from exc

        user_update: dict[str, Any] = {}
        if email and not user.get("email"):
            user_update["email"] = email
        if email_verified and not bool(user.get("email_verified")):
            user_update["email_verified"] = True
        if name and not user.get("name"):
            user_update["name"] = name
        if avatar_url and not user.get("avatar_url"):
            user_update["avatar_url"] = avatar_url

        if user_update:
            try:
                self._execute(
                    self.client.table("app_users").update(user_update).eq("id", user["id"]),
                    context="google_update_user_profile",
                )
                user = self._get_user_by_id(user["id"]) or user
            except Exception:
                logger.warning("google login user profile update failed for user_id=%s", user.get("id"))

        self._touch_last_login(user["id"])
        refreshed_user = self._get_user_by_id(user["id"]) or user
        session = self._create_session(user["id"], ip=ip, user_agent=user_agent)
        self._log_event(user_id=user["id"], event="LOGIN_SUCCESS", metadata={"provider": "google", "ip": ip})
        return refreshed_user, session

    def create_email_verification_token(self, user_id: str) -> str | None:
        user = self._get_user_by_id(user_id)
        if not user:
            raise AuthError("User not found.", status_code=404)
        if bool(user.get("email_verified")):
            return None
        if not _normalize_email(user.get("email") or ""):
            return None

        token, _ = self._create_action_token(
            user_id=user_id,
            action="email_verify",
            ttl_minutes=self.verify_token_ttl_minutes,
            metadata={"purpose": "email_verification"},
        )
        self._log_event(user_id=user_id, event="EMAIL_VERIFY_TOKEN_CREATED", metadata={})
        return token

    def verify_email_from_token(self, token: str) -> dict[str, Any]:
        token_row = self._consume_action_token(action="email_verify", raw_token=token)
        if not token_row:
            raise AuthError("Invalid or expired verification token.", status_code=400)

        user_id = token_row.get("user_id")
        if not user_id:
            raise AuthError("Invalid verification token.", status_code=400)

        self._execute(
            self.client.table("app_users").update({"email_verified": True}).eq("id", user_id),
            context="verify_email_update_user",
        )
        self._log_event(user_id=user_id, event="EMAIL_VERIFY_SUCCESS", metadata={})
        user = self._get_user_by_id(user_id)
        if not user:
            raise AuthError("User not found after verification.", status_code=404)
        return user

    def create_password_reset_token(self, email: str) -> str | None:
        normalized_email = _normalize_email(email)
        if not normalized_email:
            return None

        user = self._get_user_by_email(normalized_email)
        if not user:
            self._log_event(
                user_id=None,
                event="PASSWORD_RESET_REQUEST",
                metadata={"status": "ignored_user_not_found"},
            )
            return None

        token, _ = self._create_action_token(
            user_id=user["id"],
            action="password_reset",
            ttl_minutes=self.reset_token_ttl_minutes,
            metadata={"purpose": "password_reset"},
        )
        self._log_event(
            user_id=user["id"],
            event="PASSWORD_RESET_REQUEST",
            metadata={"status": "token_created"},
        )
        return token

    def reset_password_from_token(
        self,
        token: str,
        new_password: str,
        *,
        ip: str | None,
        user_agent: str | None,
    ) -> tuple[dict[str, Any], AuthSession]:
        token_row = self._consume_action_token(action="password_reset", raw_token=token)
        if not token_row:
            raise AuthError("Invalid or expired reset token.", status_code=400)

        user_id = token_row.get("user_id")
        if not user_id:
            raise AuthError("Invalid reset token.", status_code=400)

        user = self._get_user_by_id(user_id)
        if not user:
            raise AuthError("User not found.", status_code=404)

        normalized_email = _normalize_email(user.get("email") or "")
        if not normalized_email:
            raise AuthError("Cannot set password for account without email.", status_code=400)

        password_hash = self._hasher.hash(new_password)
        existing_password_identity = self._get_identity(provider="password", provider_user_id=normalized_email)
        if existing_password_identity:
            self._execute(
                self.client.table("auth_identities")
                .update({"password_hash": password_hash, "user_id": user_id})
                .eq("id", existing_password_identity["id"]),
                context="reset_password_update_identity",
            )
        else:
            self._execute(
                self.client.table("auth_identities").insert(
                    {
                        "user_id": user_id,
                        "provider": "password",
                        "provider_user_id": normalized_email,
                        "password_hash": password_hash,
                    }
                ),
                context="reset_password_insert_identity",
            )

        self._execute(
            self.client.table("app_users").update({"email_verified": True}).eq("id", user_id),
            context="reset_password_mark_verified",
        )
        self.revoke_all_user_sessions(user_id=user_id)
        self._touch_last_login(user_id)
        refreshed_user = self._get_user_by_id(user_id) or user
        session = self._create_session(user_id, ip=ip, user_agent=user_agent)
        self._log_event(user_id=user_id, event="PASSWORD_RESET_SUCCESS", metadata={})
        return refreshed_user, session

    def get_session_id_from_token(self, session_token: str) -> str | None:
        session = self._get_active_session_from_token(session_token)
        if not session:
            return None
        return str(session.get("id") or "") or None

    def list_active_sessions(self, user_id: str, current_session_token: str | None) -> list[dict[str, Any]]:
        current_hash = _hash_session_token(current_session_token) if current_session_token else None
        rows = (
            self._execute(
                self.client.table("auth_sessions")
                .select("id, session_token_hash, created_at, expires_at, ip, user_agent")
                .eq("user_id", user_id)
                .is_("revoked_at", "null")
                .order("created_at", desc=True)
                .limit(20),
                context="list_active_sessions",
            ).data
            or []
        )

        sessions: list[dict[str, Any]] = []
        now = _utcnow()
        for row in rows:
            expires_at = _parse_datetime(row.get("expires_at"))
            if expires_at is None or expires_at <= now:
                try:
                    self._execute(
                        self.client.table("auth_sessions")
                        .update({"revoked_at": now.isoformat()})
                        .eq("id", row["id"])
                        .is_("revoked_at", "null"),
                        context="list_active_sessions_revoke_expired",
                    )
                except Exception:
                    logger.warning("Failed to revoke expired session id=%s", row.get("id"))
                continue

            sessions.append(
                {
                    "id": str(row.get("id")),
                    "created_at": row.get("created_at"),
                    "expires_at": row.get("expires_at"),
                    "ip": row.get("ip"),
                    "user_agent": row.get("user_agent"),
                    "is_current": bool(current_hash and row.get("session_token_hash") == current_hash),
                }
            )

        return sessions

    def list_security_alerts(self, user_id: str, *, limit: int | None = None) -> list[dict[str, Any]]:
        if not user_id:
            return []

        max_limit = max(1, int(self._settings.AUTH_SECURITY_ALERT_FETCH_LIMIT))
        safe_limit = max(1, min(int(limit or max_limit), max_limit))
        rows = (
            self._execute(
                self.client.table("auth_audit_log")
                .select("id, event, metadata, created_at")
                .eq("user_id", user_id)
                .in_("event", [SECURITY_ALERT_LOGIN_FAIL_BURST_IP, SECURITY_ALERT_LOGIN_FAIL_BURST_ACCOUNT])
                .order("created_at", desc=True)
                .limit(safe_limit),
                context="list_security_alerts",
            ).data
            or []
        )

        return [
            {
                "id": str(row.get("id") or ""),
                "event": str(row.get("event") or ""),
                "metadata": row.get("metadata") if isinstance(row.get("metadata"), dict) else {},
                "created_at": row.get("created_at"),
            }
            for row in rows
            if str(row.get("id") or "").strip() and str(row.get("event") or "").strip()
        ]

    def revoke_session_by_id(self, user_id: str, session_id: str, current_session_token: str | None) -> bool:
        rows = (
            self._execute(
                self.client.table("auth_sessions")
                .select("id, session_token_hash")
                .eq("id", session_id)
                .eq("user_id", user_id)
                .limit(1),
                context="revoke_session_by_id_lookup",
            ).data
            or []
        )
        if not rows:
            return False

        current_hash = _hash_session_token(current_session_token) if current_session_token else None
        target_hash = rows[0].get("session_token_hash")
        if current_hash and target_hash == current_hash:
            raise AuthError("Cannot revoke your current session from this action.", status_code=400)

        self._execute(
            self.client.table("auth_sessions")
            .update({"revoked_at": _utcnow().isoformat()})
            .eq("id", session_id)
            .eq("user_id", user_id)
            .is_("revoked_at", "null"),
            context="revoke_session_by_id_update",
        )
        self._log_event(user_id=user_id, event="SESSION_REVOKED", metadata={"session_id": session_id})
        return True

    def revoke_other_sessions(self, user_id: str, current_session_token: str | None) -> None:
        query = (
            self.client.table("auth_sessions")
            .update({"revoked_at": _utcnow().isoformat()})
            .eq("user_id", user_id)
            .is_("revoked_at", "null")
        )
        current_hash = _hash_session_token(current_session_token) if current_session_token else None
        if current_hash:
            query = query.neq("session_token_hash", current_hash)
        self._execute(query, context="revoke_other_sessions")
        self._log_event(user_id=user_id, event="SESSIONS_REVOKE_OTHERS", metadata={})

    def revoke_all_user_sessions(self, user_id: str) -> None:
        self._execute(
            self.client.table("auth_sessions")
            .update({"revoked_at": _utcnow().isoformat()})
            .eq("user_id", user_id)
            .is_("revoked_at", "null"),
            context="revoke_all_user_sessions",
        )

    def get_user_from_session_token(self, session_token: str) -> Optional[dict[str, Any]]:
        if not session_token:
            return None
        session = self._get_active_session_from_token(session_token)
        if not session:
            return None
        return self._get_user_by_id(session.get("user_id"))

    def revoke_session(self, session_token: str) -> None:
        if not session_token:
            return
        token_hash = _hash_session_token(session_token)
        self._execute(
            self.client.table("auth_sessions")
            .update({"revoked_at": _utcnow().isoformat()})
            .eq("session_token_hash", token_hash)
            .is_("revoked_at", "null"),
            context="revoke_session",
        )

    def _get_active_session_from_token(self, session_token: str) -> Optional[dict[str, Any]]:
        token_hash = _hash_session_token(session_token)
        rows = self._execute(
            self.client.table("auth_sessions").select("*").eq("session_token_hash", token_hash).limit(1),
            context="get_active_session_from_token",
        ).data
        if not rows:
            return None

        session = rows[0]
        if session.get("revoked_at"):
            return None

        expires_at = _parse_datetime(session.get("expires_at"))
        if expires_at is None or expires_at <= _utcnow():
            try:
                self._execute(
                    self.client.table("auth_sessions")
                    .update({"revoked_at": _utcnow().isoformat()})
                    .eq("id", session["id"])
                    .is_("revoked_at", "null"),
                    context="auto_revoke_expired_session",
                )
            except Exception:
                logger.warning("Failed to auto-revoke expired session id=%s", session.get("id"))
            return None
        return session

    def _create_action_token(
        self,
        *,
        user_id: str,
        action: str,
        ttl_minutes: int,
        metadata: dict[str, Any] | None = None,
    ) -> tuple[str, datetime]:
        now = _utcnow()
        expires_at = now + timedelta(minutes=max(1, ttl_minutes))

        # Keep only one active token per action/user to reduce blast radius.
        self._execute(
            self.client.table("auth_action_tokens")
            .update({"used_at": now.isoformat()})
            .eq("user_id", user_id)
            .eq("action", action)
            .is_("used_at", "null"),
            context="invalidate_existing_action_tokens",
        )

        raw_token = secrets.token_urlsafe(48)
        self._execute(
            self.client.table("auth_action_tokens").insert(
                {
                    "user_id": user_id,
                    "action": action,
                    "token_hash": _hash_action_token(raw_token),
                    "expires_at": expires_at.isoformat(),
                    "metadata": metadata or {},
                }
            ),
            context="create_action_token",
        )
        return raw_token, expires_at

    def _consume_action_token(self, *, action: str, raw_token: str) -> Optional[dict[str, Any]]:
        cleaned = (raw_token or "").strip()
        if not cleaned:
            return None
        token_hash = _hash_action_token(cleaned)

        rows = (
            self._execute(
                self.client.table("auth_action_tokens")
                .select("*")
                .eq("action", action)
                .eq("token_hash", token_hash)
                .limit(1),
                context="consume_action_token_lookup",
            ).data
            or []
        )
        if not rows:
            return None

        row = rows[0]
        if row.get("used_at"):
            return None

        expires_at = _parse_datetime(row.get("expires_at"))
        now = _utcnow()
        if expires_at is None or expires_at <= now:
            try:
                self._execute(
                    self.client.table("auth_action_tokens")
                    .update({"used_at": now.isoformat()})
                    .eq("id", row["id"])
                    .is_("used_at", "null"),
                    context="consume_action_token_expired_mark_used",
                )
            except Exception:
                logger.warning("Failed to mark expired action token as used: id=%s", row.get("id"))
            return None

        self._execute(
            self.client.table("auth_action_tokens")
            .update({"used_at": now.isoformat()})
            .eq("id", row["id"])
            .is_("used_at", "null"),
            context="consume_action_token_mark_used",
        )
        return row

    def _create_session(self, user_id: str, *, ip: str | None, user_agent: str | None) -> AuthSession:
        token = secrets.token_urlsafe(48)
        now = _utcnow()
        expires_at = now + self.session_ttl
        payload = {
            "session_token_hash": _hash_session_token(token),
            "user_id": user_id,
            "expires_at": expires_at.isoformat(),
            "ip": ip,
            "user_agent": (user_agent or "")[:512] or None,
        }
        self._execute(self.client.table("auth_sessions").insert(payload), context="create_session")
        return AuthSession(token=token, expires_at=expires_at)

    def _touch_last_login(self, user_id: str) -> None:
        self._execute(
            self.client.table("app_users").update({"last_login_at": _utcnow().isoformat()}).eq("id", user_id),
            context="touch_last_login",
        )

    def _get_user_by_id(self, user_id: str | None) -> Optional[dict[str, Any]]:
        if not user_id:
            return None
        rows = self._execute(
            self.client.table("app_users").select("*").eq("id", user_id).limit(1),
            context="get_user_by_id",
        ).data
        return rows[0] if rows else None

    def _get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        normalized_email = _normalize_email(email)
        if not normalized_email:
            return None
        rows = self._execute(
            self.client.table("app_users").select("*").eq("email", normalized_email).limit(1),
            context="get_user_by_email",
        ).data
        return rows[0] if rows else None

    def _get_identity(self, *, provider: str, provider_user_id: str) -> Optional[dict[str, Any]]:
        rows = self._execute(
            self.client.table("auth_identities")
            .select("*")
            .eq("provider", provider)
            .eq("provider_user_id", provider_user_id)
            .limit(1),
            context="get_identity",
        ).data
        return rows[0] if rows else None

    def _verify_google_id_token(self, raw_id_token: str) -> dict[str, Any]:
        if not self._settings.GOOGLE_CLIENT_ID:
            raise AuthError("Google sign-in is not configured on the backend.", status_code=503)

        try:
            from google.auth.transport import requests as google_requests
            from google.oauth2 import id_token as google_id_token

            claims = google_id_token.verify_oauth2_token(
                raw_id_token,
                google_requests.Request(),
                self._settings.GOOGLE_CLIENT_ID,
            )
            issuer = claims.get("iss")
            if issuer not in {"accounts.google.com", "https://accounts.google.com"}:
                raise AuthError("Invalid token issuer.", status_code=401)
            return claims
        except AuthError:
            raise
        except Exception as exc:
            raise AuthError("Invalid Google ID token.", status_code=401) from exc

    def _log_event(self, *, user_id: str | None, event: str, metadata: dict[str, Any]) -> None:
        safe_metadata = metadata if isinstance(metadata, dict) else {}
        self._write_audit_log(user_id=user_id, event=event, metadata=safe_metadata)
        self._evaluate_security_alerts(user_id=user_id, event=event, metadata=safe_metadata)

    def _write_audit_log(self, *, user_id: str | None, event: str, metadata: dict[str, Any]) -> None:
        try:
            self._execute(
                self.client.table("auth_audit_log").insert(
                    {
                        "user_id": user_id,
                        "event": event,
                        "metadata": metadata,
                    }
                ),
                context="log_event",
            )
        except Exception:
            logger.warning("Failed to write auth audit log: event=%s user_id=%s", event, user_id)

    def _evaluate_security_alerts(self, *, user_id: str | None, event: str, metadata: dict[str, Any]) -> None:
        if event != "LOGIN_FAIL":
            return
        try:
            self._evaluate_login_fail_burst_alerts(user_id=user_id, metadata=metadata)
        except Exception:
            logger.warning("Failed to evaluate security alerts for event=%s", event)

    def _evaluate_login_fail_burst_alerts(self, *, user_id: str | None, metadata: dict[str, Any]) -> None:
        ip = str(metadata.get("ip") or "").strip()
        provider = str(metadata.get("provider") or "").strip() or "unknown"
        email_hash = str(metadata.get("email_hash") or "").strip()
        threshold = self.security_alert_fail_threshold
        window_minutes = self.security_alert_window_minutes
        window_start = (_utcnow() - timedelta(minutes=window_minutes)).isoformat()

        rows = (
            self._execute(
                self.client.table("auth_audit_log")
                .select("id, user_id, metadata")
                .eq("event", "LOGIN_FAIL")
                .gte("created_at", window_start)
                .limit(300),
                context="security_alert_login_fail_window",
            ).data
            or []
        )

        if ip:
            ip_count = sum(
                1
                for row in rows
                if str(self._metadata_get(row.get("metadata"), "ip") or "").strip() == ip
                and str(self._metadata_get(row.get("metadata"), "provider") or "").strip() == provider
            )
            if ip_count >= threshold:
                self._emit_security_alert(
                    user_id=user_id,
                    event=SECURITY_ALERT_LOGIN_FAIL_BURST_IP,
                    dedup_key=f"{provider}:ip:{ip}",
                    metadata={
                        "provider": provider,
                        "ip": ip,
                        "fail_count": ip_count,
                        "window_minutes": window_minutes,
                    },
                )

        if user_id:
            user_id_str = str(user_id)
            account_count = sum(1 for row in rows if str(row.get("user_id") or "").strip() == user_id_str)
            if account_count >= threshold:
                self._emit_security_alert(
                    user_id=user_id_str,
                    event=SECURITY_ALERT_LOGIN_FAIL_BURST_ACCOUNT,
                    dedup_key=f"{provider}:user:{user_id_str}",
                    metadata={
                        "provider": provider,
                        "ip": ip or None,
                        "fail_count": account_count,
                        "window_minutes": window_minutes,
                    },
                )
        elif email_hash:
            email_count = sum(
                1
                for row in rows
                if str(self._metadata_get(row.get("metadata"), "email_hash") or "").strip() == email_hash
                and str(self._metadata_get(row.get("metadata"), "provider") or "").strip() == provider
            )
            if email_count >= threshold:
                self._emit_security_alert(
                    user_id=None,
                    event=SECURITY_ALERT_LOGIN_FAIL_BURST_ACCOUNT,
                    dedup_key=f"{provider}:email:{email_hash}",
                    metadata={
                        "provider": provider,
                        "email_hash": email_hash,
                        "ip": ip or None,
                        "fail_count": email_count,
                        "window_minutes": window_minutes,
                    },
                )

    def _emit_security_alert(self, *, user_id: str | None, event: str, dedup_key: str, metadata: dict[str, Any]) -> None:
        dedup_minutes = max(1, int(self._settings.AUTH_SECURITY_ALERT_DEDUP_MINUTES))
        dedup_start = (_utcnow() - timedelta(minutes=dedup_minutes)).isoformat()
        existing_rows = (
            self._execute(
                self.client.table("auth_audit_log")
                .select("id, metadata")
                .eq("event", event)
                .gte("created_at", dedup_start)
                .limit(120),
                context="security_alert_dedup_lookup",
            ).data
            or []
        )

        for row in existing_rows:
            existing_key = self._metadata_get(row.get("metadata"), "dedup_key")
            if str(existing_key or "").strip() == dedup_key:
                return

        payload = dict(metadata)
        payload["dedup_key"] = dedup_key
        payload["dedup_minutes"] = dedup_minutes
        self._write_audit_log(user_id=user_id, event=event, metadata=payload)
        logger.warning("Auth security alert emitted: event=%s dedup_key=%s user_id=%s", event, dedup_key, user_id or "none")

    def _metadata_get(self, metadata: Any, key: str) -> Any:
        if isinstance(metadata, dict):
            return metadata.get(key)
        return None

    def _execute(self, builder, *, context: str):
        try:
            return builder.execute()
        except APIError as exc:
            code = getattr(exc, "code", "")
            message = str(exc).lower()
            if code == "PGRST205" or "schema cache" in message:
                raise AuthError(
                    "Authentication tables are missing. Please apply migrations 020 through 023.",
                    status_code=500,
                ) from exc
            raise


_auth_service_instance: Optional[AuthService] = None


def get_auth_service() -> AuthService:
    global _auth_service_instance
    if _auth_service_instance is None:
        _auth_service_instance = AuthService()
    return _auth_service_instance
