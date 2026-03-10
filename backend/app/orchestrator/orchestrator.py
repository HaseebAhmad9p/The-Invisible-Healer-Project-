from __future__ import annotations

import logging
import threading
import time
from typing import Any, Optional

import httpx

from .config import OrchestratorConfig
from .datasets import DATASET_REGISTRY, DatasetDefinition
from .memory_cache import CacheResult, CacheStatus, InMemoryCache
from .redis_cache import RedisCache
from .llm_cache import LLMCache
from ..services.storage.supabase_store import get_supabase_store

logger = logging.getLogger(__name__)

_LOAD_DELAY = 0.15  # seconds between sequential DB fetches to avoid connection exhaustion
_LOAD_MAX_RETRIES = 3
_LOAD_RETRY_BASE_DELAY = 1.0  # seconds


def _is_transient_load_error(exc: Exception) -> bool:
    if isinstance(exc, (OSError, httpx.ReadError, httpx.ConnectError, httpx.TimeoutException)):
        return True
    message = str(exc).lower()
    return (
        "resource temporarily unavailable" in message
        or "temporarily unavailable" in message
        or "timed out" in message
        or "timeout" in message
    )


class Orchestrator:
    def __init__(self, config: Optional[OrchestratorConfig] = None) -> None:
        self._config = config or OrchestratorConfig()
        self._store = get_supabase_store()
        self._dataset_cache = InMemoryCache(max_items=self._config.l1_max_items)
        self._redis_cache = RedisCache(
            redis_url=self._config.redis_url,
            prefix=self._config.redis_prefix,
            enabled=bool(self._config.redis_url),
        )
        self._llm_cache = LLMCache(
            memory_cache=InMemoryCache(max_items=self._config.l1_max_items),
            redis_cache=self._redis_cache,
            config=self._config,
        )
        self._dataset_meta: dict[str, dict[str, Any]] = {}
        self._stats = {
            "l1_hits": 0,
            "l2_hits": 0,
            "db_hits": 0,
            "misses": 0,
            "stale_served": 0,
        }
        self._refresh_lock = threading.Lock()
        self._refresh_inflight: set[str] = set()
        self._refresh_pending: set[str] = set()  # queued for next refresh pass
        self._refresh_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._refresh_nudge = threading.Event()  # signal refresh thread to wake early
        self._dataset_load_locks: dict[str, threading.Lock] = {}
        self._dataset_load_locks_guard = threading.Lock()
        self._started = False

    @property
    def llm_cache(self) -> LLMCache:
        return self._llm_cache

    def startup(self) -> None:
        if self._started:
            return
        self._started = True

        if self._redis_cache.enabled:
            if self._redis_cache.ping():
                logger.info("[orchestrator] Redis connected")
            else:
                logger.warning("[orchestrator] Redis unavailable; continuing without L2")

        # Prewarm BEFORE starting refresh thread to avoid racing for connections
        if self._config.prewarm_datasets or self._config.prewarm_llm_cache:
            if self._config.prewarm_blocking:
                self._prewarm()
            else:
                threading.Thread(target=self._prewarm, daemon=True).start()

        self._start_refresh_thread()

    def shutdown(self) -> None:
        self._stop_event.set()
        self._redis_cache.close()

    def _prewarm(self) -> None:
        if self._config.prewarm_datasets:
            self.warm_all()
        if self._config.prewarm_llm_cache:
            warmed = self._llm_cache.prewarm()
            logger.info("[orchestrator] LLM cache prewarm loaded: %s", warmed)

    def _start_refresh_thread(self) -> None:
        if self._refresh_thread is not None:
            return

        def _loop() -> None:
            while not self._stop_event.is_set():
                # Wait for either the interval OR a nudge from _schedule_refresh
                self._refresh_nudge.wait(timeout=self._config.refresh_interval_seconds)
                self._refresh_nudge.clear()
                if self._stop_event.is_set():
                    break

                # Drain pending queue first (stale-triggered refreshes)
                with self._refresh_lock:
                    pending = list(self._refresh_pending)
                    self._refresh_pending.clear()
                if pending:
                    for dataset_name in pending:
                        if self._stop_event.is_set():
                            break
                        self.refresh_dataset(dataset_name)
                        time.sleep(_LOAD_DELAY)
                else:
                    # No pending → do a full periodic refresh of all datasets
                    for dataset_name in DATASET_REGISTRY.keys():
                        if self._stop_event.is_set():
                            break
                        self.refresh_dataset(dataset_name)
                        time.sleep(_LOAD_DELAY)

        self._refresh_thread = threading.Thread(target=_loop, daemon=True)
        self._refresh_thread.start()

    def warm_all(self) -> None:
        logger.info("[orchestrator] Prewarming datasets...")
        for dataset_name in DATASET_REGISTRY.keys():
            self.refresh_dataset(dataset_name)
            time.sleep(_LOAD_DELAY)
        logger.info("[orchestrator] Prewarming complete")

    def get_dataset(self, dataset_name: str) -> list[dict]:
        definition = DATASET_REGISTRY.get(dataset_name)
        if definition is None:
            return []

        cache_key = self._dataset_key(dataset_name)
        result = self._dataset_cache.get(cache_key)
        if result.status != CacheStatus.miss:
            self._stats["l1_hits"] += 1
            if result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
                self._schedule_refresh(dataset_name)
            return result.value if isinstance(result.value, list) else []

        result = self._redis_cache.get(cache_key)
        if result.status != CacheStatus.miss:
            self._stats["l2_hits"] += 1
            if result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
                self._schedule_refresh(dataset_name)
            self._dataset_cache.set(
                cache_key,
                result.value,
                ttl_seconds=self._config.l1_ttl_seconds,
                stale_seconds=self._config.l1_stale_seconds,
                found=result.found,
            )
            return result.value if isinstance(result.value, list) else []

        # Single-flight guard: only one request loads a given dataset at a time.
        load_lock = self._dataset_load_lock(dataset_name)
        with load_lock:
            # Recheck L1 after waiting for another inflight load.
            result = self._dataset_cache.get(cache_key)
            if result.status != CacheStatus.miss:
                self._stats["l1_hits"] += 1
                if result.status == CacheStatus.stale:
                    self._stats["stale_served"] += 1
                    self._schedule_refresh(dataset_name)
                return result.value if isinstance(result.value, list) else []

            # Recheck L2 after waiting as well.
            result = self._redis_cache.get(cache_key)
            if result.status != CacheStatus.miss:
                self._stats["l2_hits"] += 1
                if result.status == CacheStatus.stale:
                    self._stats["stale_served"] += 1
                    self._schedule_refresh(dataset_name)
                self._dataset_cache.set(
                    cache_key,
                    result.value,
                    ttl_seconds=self._config.l1_ttl_seconds,
                    stale_seconds=self._config.l1_stale_seconds,
                    found=result.found,
                )
                return result.value if isinstance(result.value, list) else []

            data = self._load_dataset(definition)
            self._stats["db_hits"] += 1
            if data is not None:
                self._set_dataset_cache(dataset_name, data)
                return data
            self._stats["misses"] += 1
            return []

    def get_by_id(self, dataset_name: str, entity_id: str) -> Optional[dict]:
        if not entity_id:
            return None
        definition = DATASET_REGISTRY.get(dataset_name)
        if definition is None:
            return None

        item_key = self._dataset_item_key(dataset_name, entity_id)
        result = self._dataset_cache.get(item_key)
        if result.status != CacheStatus.miss:
            self._stats["l1_hits"] += 1
            if result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
                self._schedule_refresh(dataset_name)
            return result.value if result.found else None

        result = self._redis_cache.get(item_key)
        if result.status != CacheStatus.miss:
            self._stats["l2_hits"] += 1
            if result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
                self._schedule_refresh(dataset_name)
            self._dataset_cache.set(
                item_key,
                result.value,
                ttl_seconds=self._config.l1_ttl_seconds,
                stale_seconds=self._config.l1_stale_seconds,
                found=result.found,
            )
            return result.value if result.found else None

        data = self.get_dataset(dataset_name)
        found = None
        for item in data:
            if item.get(definition.id_field) == entity_id:
                found = item
                break

        self._set_item_cache(dataset_name, entity_id, found)
        if found is None:
            self._stats["misses"] += 1
        return found

    def refresh_dataset(self, dataset_name: str) -> None:
        definition = DATASET_REGISTRY.get(dataset_name)
        if definition is None:
            return
        with self._refresh_lock:
            if dataset_name in self._refresh_inflight:
                return
            self._refresh_inflight.add(dataset_name)

        load_lock = self._dataset_load_lock(dataset_name)
        if not load_lock.acquire(blocking=False):
            with self._refresh_lock:
                self._refresh_inflight.discard(dataset_name)
            return

        try:
            data = self._load_dataset(definition)
            if data is not None:
                self._set_dataset_cache(dataset_name, data)
            # On failure (None), keep existing cached data instead of caching empty
        finally:
            load_lock.release()
            with self._refresh_lock:
                self._refresh_inflight.discard(dataset_name)

    def invalidate_dataset(self, dataset_name: str) -> None:
        if dataset_name not in DATASET_REGISTRY:
            return
        prefix = f"{self._dataset_key(dataset_name)}"
        self._dataset_cache.invalidate_prefix(prefix)
        self._redis_cache.invalidate_prefix(prefix)
        self._dataset_meta.pop(dataset_name, None)

    def invalidate_entity_type(self, entity_type: str) -> None:
        if entity_type in DATASET_REGISTRY:
            self.invalidate_dataset(entity_type)

    def get_stats(self) -> dict:
        return {
            "datasets": {
                "stats": dict(self._stats),
                "counts": {name: meta.get("count", 0) for name, meta in self._dataset_meta.items()},
                "last_refresh": {name: meta.get("last_refresh") for name, meta in self._dataset_meta.items()},
                "l1_size": self._dataset_cache.size(),
            },
            "redis": {
                "enabled": self._redis_cache.enabled,
                "healthy": self._redis_cache.ping() if self._redis_cache.enabled else False,
            },
            "llm_cache": self._llm_cache.stats(),
        }

    def _schedule_refresh(self, dataset_name: str) -> None:
        """Queue a dataset for refresh on the single refresh thread (no new threads)."""
        with self._refresh_lock:
            self._refresh_pending.add(dataset_name)
        self._refresh_nudge.set()  # wake the refresh thread early

    def _load_dataset(self, definition: DatasetDefinition) -> list[dict] | None:
        """Load a dataset from Supabase with retry. Returns None on total failure."""
        last_error: Exception | None = None
        for attempt in range(_LOAD_MAX_RETRIES):
            try:
                response = self._store.client.table(definition.table).select("*").execute()
                return response.data or []
            except Exception as exc:
                last_error = exc
                retryable = _is_transient_load_error(exc)
                if retryable and attempt < _LOAD_MAX_RETRIES - 1:
                    delay = _LOAD_RETRY_BASE_DELAY * (2 ** attempt)
                    logger.warning(
                        "[orchestrator] Dataset load retry %s/%s (%s): %s – retrying in %.1fs",
                        attempt + 1, _LOAD_MAX_RETRIES, definition.name, exc, delay,
                    )
                    time.sleep(delay)
                    continue
                logger.error("[orchestrator] Dataset load failed (%s): %s", definition.name, exc)
                return None
        logger.error("[orchestrator] Dataset load failed after %s retries (%s): %s", _LOAD_MAX_RETRIES, definition.name, last_error)
        return None

    def _set_dataset_cache(self, dataset_name: str, data: list[dict]) -> None:
        cache_key = self._dataset_key(dataset_name)
        self._dataset_cache.set(
            cache_key,
            data,
            ttl_seconds=self._config.l1_ttl_seconds,
            stale_seconds=self._config.l1_stale_seconds,
            found=True,
        )
        self._redis_cache.set(
            cache_key,
            data,
            ttl_seconds=self._config.l1_ttl_seconds,
            stale_seconds=self._config.l1_stale_seconds,
            found=True,
        )
        self._dataset_meta[dataset_name] = {
            "count": len(data),
            "last_refresh": time.time(),
        }

    def _set_item_cache(self, dataset_name: str, entity_id: str, item: Optional[dict]) -> None:
        item_key = self._dataset_item_key(dataset_name, entity_id)
        found = item is not None
        self._dataset_cache.set(
            item_key,
            item,
            ttl_seconds=self._config.l1_ttl_seconds,
            stale_seconds=self._config.l1_stale_seconds,
            found=found,
        )
        self._redis_cache.set(
            item_key,
            item,
            ttl_seconds=self._config.l1_ttl_seconds,
            stale_seconds=self._config.l1_stale_seconds,
            found=found,
        )

    def _dataset_key(self, dataset_name: str) -> str:
        return f"dataset:{dataset_name}"

    def _dataset_item_key(self, dataset_name: str, entity_id: str) -> str:
        return f"dataset:{dataset_name}:id:{entity_id}"

    def _dataset_load_lock(self, dataset_name: str) -> threading.Lock:
        with self._dataset_load_locks_guard:
            lock = self._dataset_load_locks.get(dataset_name)
            if lock is None:
                lock = threading.Lock()
                self._dataset_load_locks[dataset_name] = lock
            return lock


_orchestrator: Optional[Orchestrator] = None


def get_orchestrator() -> Orchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = Orchestrator()
    return _orchestrator
