from __future__ import annotations

import base64
import hashlib
import logging
import secrets
import hmac
from datetime import datetime, timezone
from urllib.parse import urlencode, urlparse

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import RedirectResponse

from ...core.config import get_settings
from ...core.rate_limit import limiter
from ...schemas.auth import (
    ActionResponse,
    AuthResponse,
    AuthSecurityAlertItem,
    AuthSecurityAlertsResponse,
    AuthSessionItem,
    AuthSessionsResponse,
    AuthUserResponse,
    ForgotPasswordRequest,
    GoogleVerifyRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    VerifyEmailRequest,
)
from ...services.auth import AuthError, get_auth_service

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

OAUTH_STATE_COOKIE = "tih_oauth_state"
OAUTH_VERIFIER_COOKIE = "tih_oauth_verifier"
OAUTH_NEXT_COOKIE = "tih_oauth_next"
OAUTH_TMP_COOKIE_TTL_SECONDS = 60 * 10
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def _parse_datetime(value: str | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _to_auth_user(raw_user: dict) -> AuthUserResponse:
    return AuthUserResponse(
        id=str(raw_user.get("id")),
        is_guest=bool(raw_user.get("is_guest")),
        email=raw_user.get("email"),
        email_verified=bool(raw_user.get("email_verified")),
        name=raw_user.get("name"),
        avatar_url=raw_user.get("avatar_url"),
        created_at=_parse_datetime(raw_user.get("created_at")),
        last_login_at=_parse_datetime(raw_user.get("last_login_at")),
    )


def _cookie_secure() -> bool:
    settings = get_settings()
    if (settings.APP_ENV or "").lower() == "production":
        return True
    samesite = (settings.AUTH_COOKIE_SAMESITE or "lax").lower()
    if samesite == "none":
        return True
    return bool(settings.AUTH_COOKIE_SECURE)


def _cookie_samesite() -> str:
    samesite = (get_settings().AUTH_COOKIE_SAMESITE or "lax").strip().lower()
    if samesite not in {"lax", "strict", "none"}:
        return "lax"
    return samesite


def _cookie_domain() -> str | None:
    domain = (get_settings().AUTH_COOKIE_DOMAIN or "").strip()
    return domain or None


def _set_session_cookie(response: Response, token: str, expires_at: datetime) -> None:
    seconds = max(0, int((expires_at - datetime.now(timezone.utc)).total_seconds()))
    settings = get_settings()
    response.set_cookie(
        key=settings.AUTH_SESSION_COOKIE_NAME,
        value=token,
        max_age=seconds,
        httponly=True,
        secure=_cookie_secure(),
        samesite=_cookie_samesite(),
        domain=_cookie_domain(),
        path="/",
    )


def _set_csrf_cookie(response: Response, csrf_token: str | None = None) -> str:
    settings = get_settings()
    token = (csrf_token or "").strip() or secrets.token_urlsafe(32)
    max_age_seconds = max(3600, int(settings.AUTH_SESSION_TTL_HOURS) * 3600)
    response.set_cookie(
        key=settings.AUTH_CSRF_COOKIE_NAME,
        value=token,
        max_age=max_age_seconds,
        httponly=False,
        secure=_cookie_secure(),
        samesite=_cookie_samesite(),
        domain=_cookie_domain(),
        path="/",
    )
    return token


def _clear_session_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.AUTH_SESSION_COOKIE_NAME,
        domain=_cookie_domain(),
        path="/",
    )


def _clear_csrf_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.AUTH_CSRF_COOKIE_NAME,
        domain=_cookie_domain(),
        path="/",
    )


def _ensure_csrf_cookie(request: Request, response: Response) -> None:
    settings = get_settings()
    existing = request.cookies.get(settings.AUTH_CSRF_COOKIE_NAME)
    if existing and existing.strip():
        return
    _set_csrf_cookie(response)


def _set_oauth_tmp_cookie(response: Response, key: str, value: str) -> None:
    response.set_cookie(
        key=key,
        value=value,
        max_age=OAUTH_TMP_COOKIE_TTL_SECONDS,
        httponly=True,
        secure=_cookie_secure(),
        samesite=_cookie_samesite(),
        domain=_cookie_domain(),
        path="/",
    )


def _clear_oauth_tmp_cookies(response: Response) -> None:
    for key in (OAUTH_STATE_COOKIE, OAUTH_VERIFIER_COOKIE, OAUTH_NEXT_COOKIE):
        response.delete_cookie(key=key, domain=_cookie_domain(), path="/")


def _safe_redirect_target(candidate: str | None) -> str:
    settings = get_settings()
    fallback = settings.AUTH_FRONTEND_REDIRECT_URL
    if not candidate:
        return fallback

    candidate = candidate.strip()
    if not candidate:
        return fallback

    parsed_candidate = urlparse(candidate)
    if not parsed_candidate.scheme or not parsed_candidate.netloc:
        return fallback

    fallback_host = urlparse(fallback).netloc
    allowed_hosts = {
        fallback_host,
        "localhost:8080",
        "127.0.0.1:8080",
        "localhost:8081",
        "127.0.0.1:8081",
        "localhost:5173",
        "127.0.0.1:5173",
        "localhost:5174",
        "127.0.0.1:5174",
    }
    if parsed_candidate.netloc not in allowed_hosts:
        return fallback
    if parsed_candidate.scheme not in {"http", "https"}:
        return fallback
    return candidate


def _auth_context(request: Request) -> tuple[str | None, str | None]:
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    return ip, user_agent


def _current_session_token(request: Request) -> str | None:
    return request.cookies.get(get_settings().AUTH_SESSION_COOKIE_NAME)


def _debug_url(base: str, token: str | None) -> str | None:
    settings = get_settings()
    if not token or not settings.AUTH_DEBUG_RETURN_TOKENS:
        return None
    separator = "&" if "?" in base else "?"
    return f"{base}{separator}token={token}"


def get_current_user_from_cookie(request: Request) -> dict:
    settings = get_settings()
    token = request.cookies.get(settings.AUTH_SESSION_COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    user = get_auth_service().get_user_from_session_token(token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    return user


def get_optional_user_from_cookie(request: Request) -> dict | None:
    settings = get_settings()
    token = request.cookies.get(settings.AUTH_SESSION_COOKIE_NAME)
    if not token:
        return None
    return get_auth_service().get_user_from_session_token(token)


def require_csrf(request: Request) -> None:
    settings = get_settings()
    if not settings.AUTH_ENFORCE_CSRF:
        return
    if request.method.upper() in SAFE_METHODS:
        return

    session_token = request.cookies.get(settings.AUTH_SESSION_COOKIE_NAME)
    if not session_token:
        # No session cookie => not a cookie-authenticated action.
        return

    cookie_token = (request.cookies.get(settings.AUTH_CSRF_COOKIE_NAME) or "").strip()
    header_token = (request.headers.get(settings.AUTH_CSRF_HEADER_NAME) or "").strip()
    if not cookie_token or not header_token or not hmac.compare_digest(cookie_token, header_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")


@router.post("/guest", response_model=AuthResponse)
@limiter.limit("10/minute")
def start_local_guest(request: Request, response: Response, _: None = Depends(require_csrf)) -> AuthResponse:
    settings = get_settings()
    if not (settings.AUTH_LOCAL_GUEST_ENABLED and settings.APP_ENV.lower() == "development" and settings.DATABASE_BACKEND == "sqlite"):
        raise HTTPException(status_code=404, detail="Guest entry is unavailable.")
    origin = request.headers.get("origin")
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(status_code=403, detail="Guest entry requires a local app origin.")
    if origin:
        try:
            parsed = urlparse(origin)
            local_origin = parsed.scheme in {"http", "https"} and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        except ValueError:
            local_origin = False
        if not local_origin:
            raise HTTPException(status_code=403, detail="Guest entry requires a local app origin.")
    existing = get_optional_user_from_cookie(request)
    if existing:
        _ensure_csrf_cookie(request, response)
        return AuthResponse(user=_to_auth_user(existing))
    ip, user_agent = _auth_context(request)
    try:
        user, session = get_auth_service().create_local_guest(ip=ip, user_agent=user_agent)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    _set_session_cookie(response, session.token, session.expires_at)
    _set_csrf_cookie(response)
    return AuthResponse(user=_to_auth_user(user))


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def register(request: Request, response: Response, payload: RegisterRequest) -> AuthResponse:
    ip, user_agent = _auth_context(request)
    try:
        user, session = get_auth_service().register_password(
            payload.email,
            payload.password,
            payload.name,
            ip=ip,
            user_agent=user_agent,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    _set_session_cookie(response, session.token, session.expires_at)
    _set_csrf_cookie(response)
    return AuthResponse(user=_to_auth_user(user))


@router.post("/login", response_model=AuthResponse)
@limiter.limit("10/minute")
def login(request: Request, response: Response, payload: LoginRequest) -> AuthResponse:
    ip, user_agent = _auth_context(request)
    try:
        user, session = get_auth_service().login_password(
            payload.email,
            payload.password,
            ip=ip,
            user_agent=user_agent,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    _set_session_cookie(response, session.token, session.expires_at)
    _set_csrf_cookie(response)
    return AuthResponse(user=_to_auth_user(user))


@router.post("/google/verify", response_model=AuthResponse)
@limiter.limit("10/minute")
def google_verify(request: Request, response: Response, payload: GoogleVerifyRequest) -> AuthResponse:
    ip, user_agent = _auth_context(request)
    try:
        user, session = get_auth_service().login_google_from_id_token(
            payload.id_token,
            ip=ip,
            user_agent=user_agent,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    _set_session_cookie(response, session.token, session.expires_at)
    _set_csrf_cookie(response)
    return AuthResponse(user=_to_auth_user(user))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, _: None = Depends(require_csrf)) -> Response:
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    settings = get_settings()
    token = request.cookies.get(settings.AUTH_SESSION_COOKIE_NAME)
    if token:
        try:
            get_auth_service().revoke_session(token)
        except Exception:
            logger.warning("Failed to revoke session token during logout")
    _clear_session_cookie(response)
    _clear_csrf_cookie(response)
    return response


@router.get("/me", response_model=AuthResponse)
def me(
    request: Request,
    response: Response,
    current_user: dict = Depends(get_current_user_from_cookie),
) -> AuthResponse:
    _ensure_csrf_cookie(request, response)
    return AuthResponse(user=_to_auth_user(current_user))


@router.post("/email-verification/resend", response_model=ActionResponse)
@limiter.limit("10/minute")
def resend_email_verification(
    request: Request,
    current_user: dict = Depends(get_current_user_from_cookie),
    _: None = Depends(require_csrf),
) -> ActionResponse:
    user_id = str(current_user.get("id") or "").strip()
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    try:
        token = get_auth_service().create_email_verification_token(user_id)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return ActionResponse(
        message="If verification is needed, a verification link has been issued.",
        debug_url=_debug_url(get_settings().AUTH_FRONTEND_VERIFY_EMAIL_URL, token),
    )


@router.post("/email-verification/verify", response_model=ActionResponse)
@limiter.limit("20/minute")
def verify_email(request: Request, payload: VerifyEmailRequest) -> ActionResponse:
    _ = request
    try:
        get_auth_service().verify_email_from_token(payload.token)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return ActionResponse(message="Email verified successfully.")


@router.post("/password/forgot", response_model=ActionResponse)
@limiter.limit("10/minute")
def forgot_password(request: Request, payload: ForgotPasswordRequest) -> ActionResponse:
    _ = request
    # Always return generic response to prevent account enumeration.
    token: str | None = None
    try:
        token = get_auth_service().create_password_reset_token(payload.email)
    except Exception:
        logger.warning("Password reset request failed unexpectedly for email=%s", payload.email)
    return ActionResponse(
        message="If an account exists for that email, a reset link has been generated.",
        debug_url=_debug_url(get_settings().AUTH_FRONTEND_RESET_PASSWORD_URL, token),
    )


@router.post("/password/reset", response_model=AuthResponse)
@limiter.limit("10/minute")
def reset_password(request: Request, response: Response, payload: ResetPasswordRequest) -> AuthResponse:
    ip, user_agent = _auth_context(request)
    try:
        user, session = get_auth_service().reset_password_from_token(
            payload.token,
            payload.new_password,
            ip=ip,
            user_agent=user_agent,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    _set_session_cookie(response, session.token, session.expires_at)
    _set_csrf_cookie(response)
    return AuthResponse(user=_to_auth_user(user))


@router.get("/sessions", response_model=AuthSessionsResponse)
def list_sessions(
    request: Request,
    response: Response,
    current_user: dict = Depends(get_current_user_from_cookie),
) -> AuthSessionsResponse:
    user_id = str(current_user.get("id") or "").strip()
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    _ensure_csrf_cookie(request, response)
    sessions = get_auth_service().list_active_sessions(user_id, _current_session_token(request))
    return AuthSessionsResponse(
        sessions=[
            AuthSessionItem(
                id=str(item.get("id") or ""),
                created_at=_parse_datetime(item.get("created_at")),
                expires_at=_parse_datetime(item.get("expires_at")),
                ip=item.get("ip"),
                user_agent=item.get("user_agent"),
                is_current=bool(item.get("is_current")),
            )
            for item in sessions
            if str(item.get("id") or "").strip()
        ]
    )


@router.get("/security-alerts", response_model=AuthSecurityAlertsResponse)
def list_security_alerts(
    current_user: dict = Depends(get_current_user_from_cookie),
) -> AuthSecurityAlertsResponse:
    user_id = str(current_user.get("id") or "").strip()
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    alerts = get_auth_service().list_security_alerts(user_id=user_id)
    return AuthSecurityAlertsResponse(
        alerts=[
            AuthSecurityAlertItem(
                id=str(item.get("id") or ""),
                event=str(item.get("event") or ""),
                created_at=_parse_datetime(item.get("created_at")),
                metadata=item.get("metadata") if isinstance(item.get("metadata"), dict) else {},
            )
            for item in alerts
            if str(item.get("id") or "").strip() and str(item.get("event") or "").strip()
        ]
    )


@router.post("/sessions/revoke-others", status_code=status.HTTP_204_NO_CONTENT)
def revoke_other_sessions(
    request: Request,
    current_user: dict = Depends(get_current_user_from_cookie),
    _: None = Depends(require_csrf),
) -> Response:
    user_id = str(current_user.get("id") or "").strip()
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    get_auth_service().revoke_other_sessions(
        user_id=user_id,
        current_session_token=_current_session_token(request),
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session_by_id(
    session_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user_from_cookie),
    _: None = Depends(require_csrf),
) -> Response:
    user_id = str(current_user.get("id") or "").strip()
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    try:
        revoked = get_auth_service().revoke_session_by_id(
            user_id=user_id,
            session_id=session_id,
            current_session_token=_current_session_token(request),
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    if not revoked:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/google/start", status_code=status.HTTP_307_TEMPORARY_REDIRECT)
@limiter.limit("20/minute")
def google_start(request: Request, next: str | None = Query(None, description="Frontend redirect URL after success")) -> RedirectResponse:
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET or not settings.GOOGLE_REDIRECT_URI:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured on the backend.",
        )

    state = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    code_challenge = base64.urlsafe_b64encode(hashlib.sha256(code_verifier.encode("utf-8")).digest()).decode("utf-8").rstrip("=")

    query = urlencode(
        {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "prompt": "select_account",
        }
    )
    auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{query}"
    response = RedirectResponse(url=auth_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
    _set_oauth_tmp_cookie(response, OAUTH_STATE_COOKIE, state)
    _set_oauth_tmp_cookie(response, OAUTH_VERIFIER_COOKIE, code_verifier)
    _set_oauth_tmp_cookie(response, OAUTH_NEXT_COOKIE, _safe_redirect_target(next))
    return response


@router.get("/google/callback", status_code=status.HTTP_307_TEMPORARY_REDIRECT)
@limiter.limit("20/minute")
def google_callback(
    request: Request,
    code: str | None = Query(None),
    state: str | None = Query(None),
) -> RedirectResponse:
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET or not settings.GOOGLE_REDIRECT_URI:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured on the backend.",
        )
    if not code or not state:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing code/state")

    cookie_state = request.cookies.get(OAUTH_STATE_COOKIE)
    code_verifier = request.cookies.get(OAUTH_VERIFIER_COOKIE)
    redirect_next = request.cookies.get(OAUTH_NEXT_COOKIE)
    safe_next = _safe_redirect_target(redirect_next)
    if not cookie_state or state != cookie_state or not code_verifier:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OAuth state")

    try:
        token_response = httpx.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
                "code_verifier": code_verifier,
            },
            timeout=15.0,
        )
        token_response.raise_for_status()
        token_payload = token_response.json()
        id_token_value = token_payload.get("id_token")
        if not id_token_value:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google ID token not returned.")

        ip, user_agent = _auth_context(request)
        user, session = get_auth_service().login_google_from_id_token(
            id_token_value,
            ip=ip,
            user_agent=user_agent,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Google callback failed")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google sign-in failed.") from exc

    redirect_response = RedirectResponse(url=safe_next, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
    _set_session_cookie(redirect_response, session.token, session.expires_at)
    _set_csrf_cookie(redirect_response)
    _clear_oauth_tmp_cookies(redirect_response)
    return redirect_response
