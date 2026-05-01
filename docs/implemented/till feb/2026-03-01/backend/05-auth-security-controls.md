# Auth And Security Controls (Backend)

## Auth Surface
Primary auth API file:
- `backend/app/api/v1/auth.py`

Implemented capabilities:
- register/login/logout/me
- Google OAuth start/callback + token verify
- email verification resend/verify
- password forgot/reset
- session list + revoke others + revoke one
- security alerts list

## Session Model
- Server-generated opaque session cookie.
- DB-backed `auth_sessions` with hash storage and revocation.
- Session cookie flags controlled by env (`secure`, `samesite`, domain, TTL).

## CSRF Controls
- Double-submit token model:
  - CSRF cookie + header check.
- Enforced by:
  - dependency `require_csrf`
  - global middleware in `main.py` for unsafe methods with session cookie.

## Authorization Controls
- Chat endpoints:
  - authenticated user required for chat message and prescription.
  - session ownership checks enforced in session manager and history APIs.
- History endpoints:
  - only owner can list/read/update/delete own sessions.

## Security Eventing
- Auth audit logs persisted.
- Alert endpoint serves detected burst-pattern login failures.
- Configurable alert windows/thresholds via env settings.

## Middleware-Level Security
- Response security headers.
- CORS allowlist + regex controls.
- Rate limiting applied for chat/auth critical endpoints.

## Security Risk Notes
- Admin API authorization is currently feature-flag gated, not role-enforced.
- Secret hygiene issue exists in tracked env files and must be corrected.
