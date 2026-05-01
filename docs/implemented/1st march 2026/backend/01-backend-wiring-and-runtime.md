# Backend Wiring And Runtime

## Entry Point
- File: `backend/app/main.py`
- FastAPI app title: `Invisible Healer Backend`

## Router Mounting
Mounted under `/api/v1`:
- `chat.router`
- `chat_history.router`
- `health_issues.router`
- `catalog.router`
- `blogs.router`
- `docs.router`
- `auth.router`

Mounted under `/admin`:
- `admin_router` from `backend/app/admin/router.py`

## Middleware And Runtime Controls
1. CORS middleware
- Uses explicit origin list plus configurable regex.
- Defaults include localhost and local network development patterns.

2. Security headers middleware
- Adds: `X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`, `Referrer-Policy`, `Permissions-Policy`, CSP baseline.
- Adds HSTS when not localhost.

3. CSRF middleware
- Enforces double-submit validation for cookie-auth write requests when `AUTH_ENFORCE_CSRF=true`.
- Exempts selected auth bootstrap endpoints.

4. Rate limiting
- SlowAPI configured globally with endpoint-level limits.

## Startup/Shutdown Behavior
Startup:
- Reads settings and startup mode (`APP_ENV`, `REQUIRE_DB_ON_STARTUP`).
- Validates Supabase connection.
- Initializes orchestrator.
- Schedules background LLM cache prewarm.

Shutdown:
- Shuts down orchestrator.

## Core Service Responsibilities
- `services/storage/supabase_store.py`: CRUD/link abstraction for Supabase tables.
- `orchestrator/orchestrator.py`: dataset and LLM cache orchestration.
- `services/chat/*`: chat flow selection, case handlers, recommendation, follow-up.
- `services/auth/*`: identity/session/token lifecycle and audit logging.

## Why This Architecture Exists
- Keep chat responses deterministic from curated data while using LLM mostly for rephrasing/parse support.
- Keep admin/content management and chatbot read/write paths in one backend.
- Keep deployment surface operationally simple (single API service for both frontends).
