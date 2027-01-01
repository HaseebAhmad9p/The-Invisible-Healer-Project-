# backend/app/main.py
import os
import hmac
import logging
import asyncio

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from .api.v1 import chat
from .api.v1 import chat_history
from .api.v1 import health_issues
from .api.v1 import catalog
from .api.v1 import blogs
from .api.v1 import docs
from .api.v1 import auth
from .admin.router import router as admin_router
from .core.database import get_supabase_client
from .core.rate_limit import limiter
from .orchestrator import get_orchestrator
from .core.config import get_settings

app = FastAPI(title="Invisible Healer Backend")

# Setup rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Setup logger
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(levelname)s:%(name)s:%(message)s"))
    logger.addHandler(handler)

# =============================================================================
# CORS Configuration - Secure by default
# =============================================================================
# In production, set ALLOWED_ORIGINS environment variable to your frontend URL(s)
# Example: ALLOWED_ORIGINS=https://myapp.com,https://www.myapp.com

# Default allowed origins for development
DEFAULT_ORIGINS = [
    "http://localhost:5173",    # Chatbot frontend (Vite)
    "http://localhost:5174",    # Admin frontend (Vite)
    "http://localhost:3000",    # Common React port
    "http://localhost:8080",    # Alternative port
    "http://localhost:8081",    # Alternative port
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:8080",
    "http://127.0.0.1:8081",
]

# Get allowed origins from environment or use defaults
allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "")
if allowed_origins_env:
    # Production: use explicit origins from environment
    ALLOWED_ORIGINS = [origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()]
else:
    # Development: use default localhost origins
    ALLOWED_ORIGINS = DEFAULT_ORIGINS

_default_dev_origin_regex = (
    r"^https?://("
    r"localhost"
    r"|127\.0\.0\.1"
    r"|192\.168\.\d{1,3}\.\d{1,3}"
    r"|10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
    r")(:\d+)?$|^https?://[a-zA-Z0-9-]+\.lhr\.life$"
)
allowed_origin_regex_env = os.getenv("ALLOWED_ORIGIN_REGEX")
if allowed_origin_regex_env is not None:
    ALLOWED_ORIGIN_REGEX = allowed_origin_regex_env.strip() or None
elif allowed_origins_env:
    # If explicit origins are set, do not expand access via regex unless explicitly provided.
    ALLOWED_ORIGIN_REGEX = None
else:
    # Development fallback: allow common LAN/tunnel origins.
    ALLOWED_ORIGIN_REGEX = _default_dev_origin_regex

logger.info(f"[CORS] Allowed origins: {ALLOWED_ORIGINS}")
logger.info(f"[CORS] Allowed origin regex: {ALLOWED_ORIGIN_REGEX or '(disabled)'}")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Requested-With", "X-CSRF-Token"],
)

app.include_router(chat.router, prefix="/api/v1")
app.include_router(chat_history.router, prefix="/api/v1")
app.include_router(health_issues.router, prefix="/api/v1")
app.include_router(catalog.router, prefix="/api/v1")
app.include_router(blogs.router, prefix="/api/v1")
app.include_router(docs.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(admin_router)


# =============================================================================
# Security Headers Middleware
# =============================================================================
@app.middleware("http")
async def add_security_headers(request: Request, call_next) -> Response:
    """Add security headers to all responses."""
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    # Only add HSTS in production (when not localhost)
    if not request.url.hostname or "localhost" not in request.url.hostname:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if request.url.path.startswith("/api/v1/auth"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    return response


@app.middleware("http")
async def enforce_csrf_middleware(request: Request, call_next) -> Response:
    """Enforce double-submit CSRF checks for cookie-authenticated write requests."""
    settings = get_settings()
    csrf_exempt_paths = {
        "/api/v1/auth/login",
        "/api/v1/auth/register",
        "/api/v1/auth/google/verify",
        "/api/v1/auth/password/forgot",
        "/api/v1/auth/password/reset",
        "/api/v1/auth/email-verification/verify",
    }
    if request.url.path in csrf_exempt_paths:
        return await call_next(request)

    if settings.AUTH_ENFORCE_CSRF and request.method.upper() not in {"GET", "HEAD", "OPTIONS"}:
        session_cookie = request.cookies.get(settings.AUTH_SESSION_COOKIE_NAME)
        if session_cookie:
            cookie_token = (request.cookies.get(settings.AUTH_CSRF_COOKIE_NAME) or "").strip()
            header_token = (request.headers.get(settings.AUTH_CSRF_HEADER_NAME) or "").strip()
            if not cookie_token or not header_token or not hmac.compare_digest(cookie_token, header_token):
                return JSONResponse(status_code=403, content={"detail": "CSRF validation failed."})

    return await call_next(request)


@app.on_event("startup")
async def startup() -> None:
    """Initialize application on startup."""
    settings = get_settings()
    logger.info("[STARTUP] Database backend: %s", settings.DATABASE_BACKEND)

    app_env = (settings.APP_ENV or "development").lower()
    require_db_env = os.getenv("REQUIRE_DB_ON_STARTUP")
    if require_db_env is None:
        require_db_on_startup = app_env == "production"
    else:
        require_db_on_startup = require_db_env.lower() in {"1", "true", "yes", "on"}

    # Verify Supabase connection
    try:
        client = get_supabase_client()
        # Test connection by fetching categories count
        response = client.table("categories").select("id", count="exact").limit(1).execute()
        logger.info(f"[STARTUP] Database connected. Categories count: {response.count or 0}")
        app.state.supabase_connected = True
    except Exception as e:
        logger.error(f"[STARTUP] Supabase connection failed: {e}")
        app.state.supabase_connected = False
        if require_db_on_startup:
            raise
        logger.warning("[STARTUP] Continuing without live Supabase connection (development mode).")

    # Initialize orchestrator (cache warm + background refresh)
    logger.info("[STARTUP] Initializing orchestrator...")
    get_orchestrator().startup(source_available=app.state.supabase_connected)
    logger.info("[STARTUP] Orchestrator initialized.")

    # Pre-warm LLM cache with all health issues and symptoms
    # Run in background so startup is not blocked.
    if not app.state.supabase_connected or settings.DATABASE_BACKEND == "sqlite":
        logger.info("[STARTUP] Skipping automatic LLM generation (local mode or database unavailable).")
        return

    try:
        from .services.llm_service import prewarm_cache
        logger.info("[STARTUP] Scheduling LLM cache pre-warm...")

        async def _run_llm_prewarm() -> None:
            try:
                logger.info("[STARTUP] Pre-warming LLM cache...")
                await prewarm_cache()
                logger.info("[STARTUP] LLM cache pre-warming complete!")
            except Exception as prewarm_exc:
                logger.warning(f"[STARTUP] LLM cache pre-warming failed (non-critical): {prewarm_exc}")

        asyncio.create_task(_run_llm_prewarm())
    except Exception as e:
        logger.warning(f"[STARTUP] LLM cache pre-warming failed (non-critical): {e}")


@app.on_event("shutdown")
async def shutdown() -> None:
    """Shutdown application resources."""
    get_orchestrator().shutdown()


@app.get("/health")
async def health_check():
    """Basic health check endpoint."""
    return {"status": "ok"}


@app.get("/local-files/{bucket}/{filename}", include_in_schema=False)
def local_image(bucket: str, filename: str):
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    from .core.local_files import image_path, IMAGE_TYPES
    if get_settings().DATABASE_BACKEND != "sqlite": raise HTTPException(404)
    try:
        path = image_path(bucket, filename)
    except ValueError:
        raise HTTPException(404)
    if not path.is_file(): raise HTTPException(404)
    return FileResponse(path, media_type=IMAGE_TYPES[path.suffix])


@app.get("/health/db")
async def db_health():
    """Database health check endpoint."""
    try:
        client = get_supabase_client()
        # Test query
        response = client.table("categories").select("id", count="exact").limit(1).execute()
        return {
            "status": "ok",
            "database": "connected",
            "categories_count": response.count or 0,
        }
    except Exception as e:
        return {
            "status": "error",
            "database": "disconnected",
            "error": str(e),
        }


@app.get("/health/cache")
async def cache_health():
    """Cache statistics endpoint."""
    stats = get_orchestrator().get_stats()
    return {
        "status": "ok",
        "cache": stats,
    }
