# Security Guidelines And Implemented Measures

## Security Guidance Baseline Used
- `.planning/SECURITY.md`
- `security threat skill.md`

Both require security as an execution gate for each plan.

## Implemented Controls In Code

### 1. HTTP/Middleware Controls
- Security headers middleware in `backend/app/main.py`.
- CORS allowlist + regex controls in `backend/app/main.py`.
- CSRF middleware for cookie-authenticated unsafe methods in `backend/app/main.py`.

### 2. Auth/Session Controls
- Server-side auth/session service in `backend/app/services/auth/service.py`.
- Session cookie + CSRF cookie lifecycle in `backend/app/api/v1/auth.py`.
- Session revocation endpoints and ownership checks.

### 3. Authorization Controls
- Chat and history endpoints require authenticated user.
- Session ownership enforced in `backend/app/services/chat/session_manager.py` and history APIs.

### 4. Anti-abuse Controls
- Rate limiting on chat/auth routes with SlowAPI.
- Login-failure burst alerting and alert query endpoint.

### 5. Secret Hygiene Improvements Implemented Earlier
- Startup key preview logging removed (per phase summary).

## Open Security Risks (Current)
1. Env/template files contain real secret values in tracked files.
2. Admin backend routes lack strict role-based authorization dependency.
3. Admin frontend uses direct browser-side Supabase access for dashboard data and auth.

## Required Immediate Security Remediation
1. Rotate and revoke exposed credentials.
2. Replace tracked env/template values with placeholders.
3. Add enforced server-side admin role authorization for all `/admin/*` routes.
4. Decide and implement one consistent auth boundary for admin.
