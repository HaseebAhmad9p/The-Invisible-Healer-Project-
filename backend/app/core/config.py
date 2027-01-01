"""
Application configuration with Supabase settings.
"""
import os
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


# Get the backend directory (where .env is located)
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Supabase Configuration
    # Use service_role key (from Supabase Dashboard > Settings > API)
    # The service_role key bypasses RLS - use for backend only!
    # Set these in backend/.env file
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    DATABASE_BACKEND: str = "sqlite"
    LOCAL_DATABASE_PATH: str = str(BACKEND_DIR / "local" / "healer.sqlite3")
    LOCAL_UPLOADS_PATH: str = str(BACKEND_DIR / "local" / "uploads")

    # Application Environment
    APP_ENV: str = "development"
    ADMIN_ENABLED: bool | None = None
    ADMIN_ALLOWED_USER_IDS: str = ""
    ADMIN_AUTH_CACHE_TTL_SECONDS: int = 60

    # LLM
    OPENAI_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_TEMPERATURE: float = 0.3
    LLM_GUIDED_QUESTIONS_ENABLED: bool = True

    # Auth Session Configuration
    AUTH_LOCAL_GUEST_ENABLED: bool = True
    AUTH_SESSION_COOKIE_NAME: str = "tih_session"
    AUTH_SESSION_TTL_HOURS: int = 24 * 30
    AUTH_COOKIE_SECURE: bool = False
    AUTH_COOKIE_SAMESITE: str = "lax"
    AUTH_COOKIE_DOMAIN: str = ""
    AUTH_CSRF_COOKIE_NAME: str = "tih_csrf"
    AUTH_CSRF_HEADER_NAME: str = "X-CSRF-Token"
    AUTH_ENFORCE_CSRF: bool = True
    AUTH_VERIFY_TOKEN_TTL_MINUTES: int = 24 * 60
    AUTH_RESET_TOKEN_TTL_MINUTES: int = 30
    AUTH_FRONTEND_VERIFY_EMAIL_URL: str = "http://localhost:8081/verify-email"
    AUTH_FRONTEND_RESET_PASSWORD_URL: str = "http://localhost:8081/reset-password"
    AUTH_DEBUG_RETURN_TOKENS: bool = False
    AUTH_SECURITY_ALERT_WINDOW_MINUTES: int = 15
    AUTH_SECURITY_ALERT_LOGIN_FAIL_THRESHOLD: int = 8
    AUTH_SECURITY_ALERT_DEDUP_MINUTES: int = 30
    AUTH_SECURITY_ALERT_FETCH_LIMIT: int = 25

    # Google OAuth / OIDC
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = ""
    AUTH_FRONTEND_REDIRECT_URL: str = "http://localhost:8081/chat"

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def __init__(self, **values):
        super().__init__(**values)
        # Keep env + pydantic in sync for modules still using os.getenv directly.
        if self.OPENAI_API_KEY:
            os.environ.setdefault("OPENAI_API_KEY", self.OPENAI_API_KEY)
        if self.LLM_MODEL:
            os.environ.setdefault("LLM_MODEL", self.LLM_MODEL)
        if self.LLM_TEMPERATURE:
            os.environ.setdefault("LLM_TEMPERATURE", str(self.LLM_TEMPERATURE))


@lru_cache
def get_settings() -> Settings:
    return Settings()
