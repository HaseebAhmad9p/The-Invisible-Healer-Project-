from __future__ import annotations

import hashlib
import hmac
import threading
import time

from fastapi import Header, HTTPException, Request, status

from ..core.config import get_settings
from ..core.database import get_supabase_client
from ..services.auth import get_auth_service
from .utils import is_admin_user_id

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
MAX_BEARER_AUTH_CACHE_TTL_SECONDS = 120
_bearer_auth_cache: dict[str, tuple[float, dict[str, str | None]]] = {}
_bearer_auth_cache_lock = threading.Lock()


def _admin_auth_cache_ttl_seconds() -> int:
    configured_ttl = int(get_settings().ADMIN_AUTH_CACHE_TTL_SECONDS or 0)
    return max(0, min(configured_ttl, MAX_BEARER_AUTH_CACHE_TTL_SECONDS))


def _bearer_cache_key(access_token: str) -> str:
    return hashlib.sha256(access_token.encode("utf-8")).hexdigest()


def _get_cached_bearer_user(access_token: str) -> dict[str, str | None] | None:
    ttl_seconds = _admin_auth_cache_ttl_seconds()
    if ttl_seconds <= 0:
        return None

    cache_key = _bearer_cache_key(access_token)
    now = time.monotonic()
    with _bearer_auth_cache_lock:
        cached = _bearer_auth_cache.get(cache_key)
        if cached is None:
            return None
        expires_at, user = cached
        if now >= expires_at:
            _bearer_auth_cache.pop(cache_key, None)
            return None
        return dict(user)


def _set_cached_bearer_user(access_token: str, user: dict[str, str | None]) -> None:
    ttl_seconds = _admin_auth_cache_ttl_seconds()
    if ttl_seconds <= 0:
        return

    cache_key = _bearer_cache_key(access_token)
    expires_at = time.monotonic() + ttl_seconds
    with _bearer_auth_cache_lock:
        _bearer_auth_cache[cache_key] = (expires_at, dict(user))


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        return None

    normalized_token = token.strip()
    return normalized_token or None


def _validate_csrf_for_cookie_auth(request: Request) -> None:
    if request.method.upper() in SAFE_METHODS:
        return

    settings = get_settings()
    cookie_token = (request.cookies.get(settings.AUTH_CSRF_COOKIE_NAME) or "").strip()
    header_token = (request.headers.get(settings.AUTH_CSRF_HEADER_NAME) or "").strip()
    if not cookie_token or not header_token or not hmac.compare_digest(cookie_token, header_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed.",
        )


def _get_admin_user_from_cookie(request: Request) -> dict[str, str | None] | None:
    session_cookie_name = get_settings().AUTH_SESSION_COOKIE_NAME
    session_token = (request.cookies.get(session_cookie_name) or "").strip()
    if not session_token:
        return None

    user = get_auth_service().get_user_from_session_token(session_token)
    if not isinstance(user, dict):
        return None

    user_id = str(user.get("id") or "").strip()
    if not user_id:
        return None

    _validate_csrf_for_cookie_auth(request)
    return {
        "id": user_id,
        "email": user.get("email"),
    }


def _get_admin_user_from_bearer_token(authorization: str | None) -> dict[str, str | None] | None:
    access_token = _extract_bearer_token(authorization)
    if not access_token:
        return None

    cached_user = _get_cached_bearer_user(access_token)
    if cached_user is not None:
        return cached_user

    try:
        user_response = get_supabase_client().auth.get_user(access_token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin token.",
        ) from exc

    user = getattr(user_response, "user", None)
    user_id = str(getattr(user, "id", "") or "").strip()
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin token.",
        )

    user_data = {
        "id": user_id,
        "email": getattr(user, "email", None),
    }
    _set_cached_bearer_user(access_token, user_data)
    return user_data


def require_admin_user(
    request: Request,
    authorization: str | None = Header(default=None),
) -> dict[str, str | None]:
    # Prefer an explicit Supabase bearer token over any legacy app-auth cookie.
    # This avoids stale `tih_session` cookies overriding the actual admin user.
    user = _get_admin_user_from_bearer_token(authorization) or _get_admin_user_from_cookie(request)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin authentication required.",
        )

    if not is_admin_user_id(user["id"]):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access denied for this user.",
        )

    return user
