from __future__ import annotations

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class OrchestratorConfig:
    redis_url: str = os.getenv("REDIS_URL", "")
    redis_prefix: str = os.getenv("ORCH_REDIS_PREFIX", "ih")
    l1_ttl_seconds: int = int(os.getenv("ORCH_L1_TTL_SECONDS", "300"))
    l1_stale_seconds: int = int(os.getenv("ORCH_L1_STALE_SECONDS", "900"))
    l1_max_items: int = int(os.getenv("ORCH_L1_MAX_ITEMS", "4096"))
    refresh_interval_seconds: int = int(os.getenv("ORCH_REFRESH_INTERVAL_SECONDS", "300"))
    dataset_error_backoff_seconds: int = int(os.getenv("ORCH_DATASET_ERROR_BACKOFF_SECONDS", "15"))
    dataset_error_backoff_max_seconds: int = int(os.getenv("ORCH_DATASET_ERROR_BACKOFF_MAX_SECONDS", "300"))
    prewarm_datasets: bool = os.getenv("ORCH_PREWARM_DATASETS", "true").lower() != "false"
    prewarm_llm_cache: bool = os.getenv("ORCH_PREWARM_LLM", "true").lower() != "false"
    # Non-blocking by default so API startup is fast even when Supabase is slow.
    prewarm_blocking: bool = os.getenv("ORCH_PREWARM_BLOCKING", "false").lower() in {"1", "true", "yes", "on"}
    llm_ttl_seconds: int = int(os.getenv("LLM_CACHE_TTL_SECONDS", "86400"))
    llm_stale_seconds: int = int(os.getenv("LLM_CACHE_STALE_SECONDS", "604800"))
    llm_prewarm_limit: int = int(os.getenv("LLM_CACHE_PREWARM_LIMIT", "2000"))
    llm_db_backoff_seconds: int = int(os.getenv("LLM_CACHE_DB_BACKOFF_SECONDS", "60"))
