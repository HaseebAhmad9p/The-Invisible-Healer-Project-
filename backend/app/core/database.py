"""
Supabase database connection module.
"""
from functools import lru_cache
from supabase import create_client, Client
from .config import get_settings


def _clean_env_value(value: str) -> str:
    """Trim whitespace and optional surrounding quotes from env values."""
    cleaned = (value or "").strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in {"'", '"'}:
        cleaned = cleaned[1:-1].strip()
    return cleaned


@lru_cache()
def get_supabase_client() -> Client:
    """Get cached Supabase client instance."""
    settings = get_settings()
    if settings.DATABASE_BACKEND == "sqlite":
        if settings.APP_ENV.lower() in {"production", "prod"}:
            raise ValueError("SQLite mode is intended for local development only")
        from .local_database import LocalClient
        return LocalClient(settings.LOCAL_DATABASE_PATH)
    if settings.DATABASE_BACKEND != "supabase":
        raise ValueError("DATABASE_BACKEND must be sqlite or supabase")
    supabase_url = _clean_env_value(settings.SUPABASE_URL)
    supabase_key = _clean_env_value(settings.SUPABASE_KEY)
    if not supabase_url or not supabase_key:
        raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in backend/.env")
    return create_client(supabase_url, supabase_key)


def get_db() -> Client:
    """Dependency injection helper for Supabase client."""
    return get_supabase_client()
