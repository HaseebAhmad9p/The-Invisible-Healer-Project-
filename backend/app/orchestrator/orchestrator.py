from __future__ import annotations

from datetime import datetime
import logging
import threading
import time
from typing import Any, Optional

import httpx

from .config import OrchestratorConfig
from .datasets import DATASET_REGISTRY, DatasetDefinition
from .llm_cache import LLMCache
from .memory_cache import CacheResult, CacheStatus, InMemoryCache
from .redis_cache import RedisCache
from ..services.storage.supabase_store import get_supabase_store

logger = logging.getLogger(__name__)

_LOAD_DELAY = 0.15
_LOAD_MAX_RETRIES = 3
_LOAD_RETRY_BASE_DELAY = 1.0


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
        self._dataset_index: dict[str, dict[str, dict[str, Any]]] = {}
        self._dataset_failures: dict[str, dict[str, Any]] = {}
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
        self._refresh_pending: set[str] = set()
        self._refresh_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._refresh_nudge = threading.Event()
        self._dataset_load_locks: dict[str, threading.Lock] = {}
        self._dataset_load_locks_guard = threading.Lock()
        self._started = False

    @property
    def llm_cache(self) -> LLMCache:
        return self._llm_cache

    def startup(self, source_available: Optional[bool] = None) -> None:
        if self._started:
            return
        self._started = True

        if self._redis_cache.enabled:
            if self._redis_cache.ping():
                logger.info("[orchestrator] Redis connected")
            else:
                logger.warning("[orchestrator] Redis unavailable; continuing without L2")

        should_prewarm = source_available is not False and (
            self._config.prewarm_datasets or self._config.prewarm_llm_cache
        )
        if source_available is False:
            self._backoff_all_datasets("Supabase unavailable at startup")
            logger.warning("[orchestrator] Skipping cache prewarm because Supabase is unavailable at startup")

        if should_prewarm:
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
                self._refresh_nudge.wait(timeout=self._config.refresh_interval_seconds)
                self._refresh_nudge.clear()
                if self._stop_event.is_set():
                    break

                with self._refresh_lock:
                    pending = list(self._refresh_pending)
                    self._refresh_pending.clear()

                targets = pending or list(DATASET_REGISTRY.keys())
                for dataset_name in targets:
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

        result = self._get_cached_dataset_result(dataset_name)
        if result.status != CacheStatus.miss:
            if result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
                self._schedule_refresh(dataset_name)
            return self._clone_dataset_rows(result.value)

        if self._is_dataset_backed_off(dataset_name):
            self._stats["misses"] += 1
            return []

        load_lock = self._dataset_load_lock(dataset_name)
        with load_lock:
            result = self._get_cached_dataset_result(dataset_name)
            if result.status != CacheStatus.miss:
                if result.status == CacheStatus.stale:
                    self._stats["stale_served"] += 1
                    self._schedule_refresh(dataset_name)
                return self._clone_dataset_rows(result.value)

            if self._is_dataset_backed_off(dataset_name):
                self._stats["misses"] += 1
                return []

            data = self._load_dataset(definition)
            self._stats["db_hits"] += 1
            if data is not None:
                self._set_dataset_cache(dataset_name, data)
                return self._clone_dataset_rows(data)

            self._stats["misses"] += 1
            return []

    def get_by_id(self, dataset_name: str, entity_id: str) -> Optional[dict]:
        if not entity_id:
            return None
        definition = DATASET_REGISTRY.get(dataset_name)
        if definition is None:
            return None

        item_key = self._dataset_item_key(dataset_name, entity_id)
        result = self._get_cached_item_result(dataset_name, entity_id)
        if result.status != CacheStatus.miss:
            if result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
                self._schedule_refresh(dataset_name)
            return self._clone_row(result.value) if result.found else None

        dataset_result = self._get_cached_dataset_result(dataset_name)
        if dataset_result.status != CacheStatus.miss:
            if dataset_result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
                self._schedule_refresh(dataset_name)
            return self._get_indexed_dataset_item(dataset_name, entity_id)

        if self._is_dataset_backed_off(dataset_name):
            self._stats["misses"] += 1
            return None

        load_lock = self._dataset_load_lock(item_key)
        with load_lock:
            result = self._get_cached_item_result(dataset_name, entity_id)
            if result.status != CacheStatus.miss:
                if result.status == CacheStatus.stale:
                    self._stats["stale_served"] += 1
                    self._schedule_refresh(dataset_name)
                return self._clone_row(result.value) if result.found else None

            dataset_result = self._get_cached_dataset_result(dataset_name)
            if dataset_result.status != CacheStatus.miss:
                if dataset_result.status == CacheStatus.stale:
                    self._stats["stale_served"] += 1
                    self._schedule_refresh(dataset_name)
                return self._get_indexed_dataset_item(dataset_name, entity_id)

            if self._is_dataset_backed_off(dataset_name):
                self._stats["misses"] += 1
                return None

            loaded, found = self._load_item(definition, entity_id)
            self._stats["db_hits"] += 1
            if loaded:
                self._set_item_cache(dataset_name, entity_id, found)
                if found is not None:
                    self._dataset_index.setdefault(dataset_name, {})[entity_id] = found
                    return self._clone_row(found)

            self._stats["misses"] += 1
            return None

    def get_related(self, dataset_name: str, field_name: str, field_value: str) -> list[dict]:
        if not field_name or field_value is None or str(field_value) == "":
            return []
        definition = DATASET_REGISTRY.get(dataset_name)
        if definition is None:
            return []

        relation_key = self._dataset_relation_key(dataset_name, field_name, field_value)
        result = self._get_cached_relation_result(dataset_name, field_name, field_value)
        if result.status != CacheStatus.miss:
            if result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
                self._schedule_refresh(dataset_name)
            return self._clone_dataset_rows(result.value)

        dataset_result = self._get_cached_dataset_result(dataset_name)
        if dataset_result.status != CacheStatus.miss:
            if dataset_result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
                self._schedule_refresh(dataset_name)
                rows = self._filter_dataset_rows(dataset_result.value, field_name, field_value)
                return self._clone_dataset_rows(rows)

            rows = self._filter_dataset_rows(dataset_result.value, field_name, field_value)
            self._set_relation_cache(dataset_name, field_name, field_value, rows)
            return self._clone_dataset_rows(rows)

        if self._is_dataset_backed_off(dataset_name):
            self._stats["misses"] += 1
            return []

        load_lock = self._dataset_load_lock(relation_key)
        with load_lock:
            result = self._get_cached_relation_result(dataset_name, field_name, field_value)
            if result.status != CacheStatus.miss:
                if result.status == CacheStatus.stale:
                    self._stats["stale_served"] += 1
                    self._schedule_refresh(dataset_name)
                return self._clone_dataset_rows(result.value)

            dataset_result = self._get_cached_dataset_result(dataset_name)
            if dataset_result.status != CacheStatus.miss:
                if dataset_result.status == CacheStatus.stale:
                    self._stats["stale_served"] += 1
                    self._schedule_refresh(dataset_name)
                    rows = self._filter_dataset_rows(dataset_result.value, field_name, field_value)
                    return self._clone_dataset_rows(rows)

                rows = self._filter_dataset_rows(dataset_result.value, field_name, field_value)
                self._set_relation_cache(dataset_name, field_name, field_value, rows)
                return self._clone_dataset_rows(rows)

            if self._is_dataset_backed_off(dataset_name):
                self._stats["misses"] += 1
                return []

            loaded, rows = self._load_related(definition, field_name, field_value)
            self._stats["db_hits"] += 1
            if loaded:
                self._set_relation_cache(dataset_name, field_name, field_value, rows)
                return self._clone_dataset_rows(rows)

            self._stats["misses"] += 1
            return []

    def refresh_dataset(self, dataset_name: str) -> None:
        definition = DATASET_REGISTRY.get(dataset_name)
        if definition is None:
            return
        if self._is_dataset_backed_off(dataset_name):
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
        finally:
            load_lock.release()
            with self._refresh_lock:
                self._refresh_inflight.discard(dataset_name)

    def invalidate_dataset(self, dataset_name: str) -> None:
        if dataset_name not in DATASET_REGISTRY:
            return
        prefix = self._dataset_key(dataset_name)
        self._dataset_cache.invalidate_prefix(prefix)
        self._redis_cache.invalidate_prefix(prefix)
        self._dataset_index.pop(dataset_name, None)
        self._dataset_failures.pop(dataset_name, None)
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
                "source_updated_at": {name: meta.get("source_updated_at") for name, meta in self._dataset_meta.items()},
                "failures": self._dataset_failure_stats(),
                "l1_size": self._dataset_cache.size(),
            },
            "redis": {
                "enabled": self._redis_cache.enabled,
                "healthy": self._redis_cache.ping() if self._redis_cache.enabled else False,
            },
            "llm_cache": self._llm_cache.stats(),
        }

    def _schedule_refresh(self, dataset_name: str) -> None:
        with self._refresh_lock:
            self._refresh_pending.add(dataset_name)
        self._refresh_nudge.set()

    def _load_dataset(self, definition: DatasetDefinition) -> list[dict] | None:
        last_error: Exception | None = None
        for attempt in range(_LOAD_MAX_RETRIES):
            try:
                response = self._store.client.table(definition.table).select("*").execute()
                rows = definition.normalize_rows(response.data or [])
                self._mark_dataset_load_success(definition.name)
                return rows
            except Exception as exc:
                last_error = exc
                retryable = _is_transient_load_error(exc)
                if retryable and attempt < _LOAD_MAX_RETRIES - 1:
                    delay = _LOAD_RETRY_BASE_DELAY * (2 ** attempt)
                    logger.warning(
                        "[orchestrator] Dataset load retry %s/%s (%s): %s - retrying in %.1fs",
                        attempt + 1,
                        _LOAD_MAX_RETRIES,
                        definition.name,
                        exc,
                        delay,
                    )
                    time.sleep(delay)
                    continue
                backoff = self._mark_dataset_load_failure(definition.name, exc)
                logger.error(
                    "[orchestrator] Dataset load failed (%s): %s; backing off for %.1fs",
                    definition.name,
                    exc,
                    backoff,
                )
                return None

        backoff = self._mark_dataset_load_failure(definition.name, last_error)
        logger.error(
            "[orchestrator] Dataset load failed after %s retries (%s): %s; backing off for %.1fs",
            _LOAD_MAX_RETRIES,
            definition.name,
            last_error,
            backoff,
        )
        return None

    def _load_item(self, definition: DatasetDefinition, entity_id: str) -> tuple[bool, Optional[dict]]:
        last_error: Exception | None = None
        for attempt in range(_LOAD_MAX_RETRIES):
            try:
                response = (
                    self._store.client.table(definition.table)
                    .select("*")
                    .eq(definition.id_field, entity_id)
                    .limit(1)
                    .execute()
                )
                rows = definition.normalize_rows(response.data or [])
                self._mark_dataset_load_success(definition.name)
                return True, rows[0] if rows else None
            except Exception as exc:
                last_error = exc
                retryable = _is_transient_load_error(exc)
                if retryable and attempt < _LOAD_MAX_RETRIES - 1:
                    delay = _LOAD_RETRY_BASE_DELAY * (2 ** attempt)
                    logger.warning(
                        "[orchestrator] Item load retry %s/%s (%s:%s): %s - retrying in %.1fs",
                        attempt + 1,
                        _LOAD_MAX_RETRIES,
                        definition.name,
                        entity_id,
                        exc,
                        delay,
                    )
                    time.sleep(delay)
                    continue
                backoff = self._mark_dataset_load_failure(definition.name, exc)
                logger.error(
                    "[orchestrator] Item load failed (%s:%s): %s; backing off for %.1fs",
                    definition.name,
                    entity_id,
                    exc,
                    backoff,
                )
                return False, None

        backoff = self._mark_dataset_load_failure(definition.name, last_error)
        logger.error(
            "[orchestrator] Item load failed after %s retries (%s:%s): %s; backing off for %.1fs",
            _LOAD_MAX_RETRIES,
            definition.name,
            entity_id,
            last_error,
            backoff,
        )
        return False, None

    def _load_related(
        self,
        definition: DatasetDefinition,
        field_name: str,
        field_value: str,
    ) -> tuple[bool, list[dict]]:
        last_error: Exception | None = None
        for attempt in range(_LOAD_MAX_RETRIES):
            try:
                response = (
                    self._store.client.table(definition.table)
                    .select("*")
                    .eq(field_name, field_value)
                    .execute()
                )
                rows = definition.normalize_rows(response.data or [])
                self._mark_dataset_load_success(definition.name)
                return True, rows
            except Exception as exc:
                last_error = exc
                retryable = _is_transient_load_error(exc)
                if retryable and attempt < _LOAD_MAX_RETRIES - 1:
                    delay = _LOAD_RETRY_BASE_DELAY * (2 ** attempt)
                    logger.warning(
                        "[orchestrator] Related load retry %s/%s (%s.%s=%s): %s - retrying in %.1fs",
                        attempt + 1,
                        _LOAD_MAX_RETRIES,
                        definition.name,
                        field_name,
                        field_value,
                        exc,
                        delay,
                    )
                    time.sleep(delay)
                    continue
                backoff = self._mark_dataset_load_failure(definition.name, exc)
                logger.error(
                    "[orchestrator] Related load failed (%s.%s=%s): %s; backing off for %.1fs",
                    definition.name,
                    field_name,
                    field_value,
                    exc,
                    backoff,
                )
                return False, []

        backoff = self._mark_dataset_load_failure(definition.name, last_error)
        logger.error(
            "[orchestrator] Related load failed after %s retries (%s.%s=%s): %s; backing off for %.1fs",
            _LOAD_MAX_RETRIES,
            definition.name,
            field_name,
            field_value,
            last_error,
            backoff,
        )
        return False, []

    def _set_dataset_cache(self, dataset_name: str, data: list[dict]) -> None:
        cache_key = self._dataset_key(dataset_name)
        item_prefix = self._dataset_item_prefix(dataset_name)
        relation_prefix = self._dataset_relation_prefix(dataset_name)
        self._dataset_cache.invalidate_prefix(item_prefix)
        self._dataset_cache.invalidate_prefix(relation_prefix)
        self._redis_cache.invalidate_prefix(item_prefix)
        self._redis_cache.invalidate_prefix(relation_prefix)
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
        self._dataset_index[dataset_name] = self._build_dataset_index(dataset_name, data)
        self._dataset_meta[dataset_name] = {
            "count": len(data),
            "last_refresh": time.time(),
            "source_updated_at": self._latest_source_timestamp(data),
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

    def _set_relation_cache(
        self,
        dataset_name: str,
        field_name: str,
        field_value: str,
        rows: list[dict],
    ) -> None:
        relation_key = self._dataset_relation_key(dataset_name, field_name, field_value)
        self._dataset_cache.set(
            relation_key,
            rows,
            ttl_seconds=self._config.l1_ttl_seconds,
            stale_seconds=self._config.l1_stale_seconds,
            found=True,
        )
        self._redis_cache.set(
            relation_key,
            rows,
            ttl_seconds=self._config.l1_ttl_seconds,
            stale_seconds=self._config.l1_stale_seconds,
            found=True,
        )

    def _get_cached_item_result(self, dataset_name: str, entity_id: str) -> CacheResult:
        item_key = self._dataset_item_key(dataset_name, entity_id)
        result = self._dataset_cache.get(item_key)
        if result.status != CacheStatus.miss:
            self._stats["l1_hits"] += 1
            return result

        result = self._redis_cache.get(item_key)
        if result.status != CacheStatus.miss:
            self._stats["l2_hits"] += 1
            self._dataset_cache.set(
                item_key,
                result.value,
                ttl_seconds=self._config.l1_ttl_seconds,
                stale_seconds=self._config.l1_stale_seconds,
                found=result.found,
            )
            return result

        return CacheResult(status=CacheStatus.miss, value=None, found=True)

    def _get_cached_relation_result(self, dataset_name: str, field_name: str, field_value: str) -> CacheResult:
        relation_key = self._dataset_relation_key(dataset_name, field_name, field_value)
        result = self._dataset_cache.get(relation_key)
        if result.status != CacheStatus.miss:
            self._stats["l1_hits"] += 1
            return result

        result = self._redis_cache.get(relation_key)
        if result.status != CacheStatus.miss:
            self._stats["l2_hits"] += 1
            self._dataset_cache.set(
                relation_key,
                result.value,
                ttl_seconds=self._config.l1_ttl_seconds,
                stale_seconds=self._config.l1_stale_seconds,
                found=result.found,
            )
            return result

        return CacheResult(status=CacheStatus.miss, value=None, found=True)

    def _get_cached_dataset_result(self, dataset_name: str) -> CacheResult:
        cache_key = self._dataset_key(dataset_name)
        result = self._dataset_cache.get(cache_key)
        if result.status != CacheStatus.miss:
            self._stats["l1_hits"] += 1
            if isinstance(result.value, list) and dataset_name not in self._dataset_index:
                self._dataset_index[dataset_name] = self._build_dataset_index(dataset_name, result.value)
            return result

        result = self._redis_cache.get(cache_key)
        if result.status != CacheStatus.miss:
            self._stats["l2_hits"] += 1
            self._dataset_cache.set(
                cache_key,
                result.value,
                ttl_seconds=self._config.l1_ttl_seconds,
                stale_seconds=self._config.l1_stale_seconds,
                found=result.found,
            )
            if isinstance(result.value, list):
                self._dataset_index[dataset_name] = self._build_dataset_index(dataset_name, result.value)
            return result

        return CacheResult(status=CacheStatus.miss, value=None, found=True)

    def _get_indexed_dataset_item(self, dataset_name: str, entity_id: str) -> Optional[dict]:
        found = self._dataset_index.get(dataset_name, {}).get(entity_id)
        self._set_item_cache(dataset_name, entity_id, found)
        if found is None:
            self._stats["misses"] += 1
            return None
        return self._clone_row(found)

    def _build_dataset_index(self, dataset_name: str, data: list[dict]) -> dict[str, dict[str, Any]]:
        definition = DATASET_REGISTRY.get(dataset_name)
        if definition is None:
            return {}

        index: dict[str, dict[str, Any]] = {}
        for item in data:
            if not isinstance(item, dict):
                continue
            item_id = item.get(definition.id_field)
            if item_id:
                index[str(item_id)] = item
        return index

    def _clone_dataset_rows(self, value: Any) -> list[dict]:
        if not isinstance(value, list):
            return []
        return [dict(item) if isinstance(item, dict) else item for item in value]

    def _clone_row(self, value: Any) -> Optional[dict]:
        if not isinstance(value, dict):
            return value
        return dict(value)

    def _filter_dataset_rows(self, value: Any, field_name: str, field_value: str) -> list[dict]:
        if not isinstance(value, list):
            return []
        expected = str(field_value)
        return [
            item
            for item in value
            if isinstance(item, dict) and str(item.get(field_name)) == expected
        ]

    def _is_dataset_backed_off(self, dataset_name: str) -> bool:
        failure = self._dataset_failures.get(dataset_name)
        if not failure:
            return False
        next_retry_at = float(failure.get("next_retry_at") or 0.0)
        return bool(next_retry_at and time.time() < next_retry_at)

    def _mark_dataset_load_success(self, dataset_name: str) -> None:
        failure = self._dataset_failures.get(dataset_name, {})
        consecutive_failures = int(failure.get("consecutive_failures") or 0)
        if consecutive_failures > 0:
            logger.info("[orchestrator] Dataset load recovered (%s)", dataset_name)
            self._dataset_failures[dataset_name] = {
                "consecutive_failures": 0,
                "last_error": None,
                "last_failure_at": failure.get("last_failure_at"),
                "last_success_at": time.time(),
                "next_retry_at": 0.0,
            }
            return
        self._dataset_failures.pop(dataset_name, None)

    def _mark_dataset_load_failure(self, dataset_name: str, exc: Exception | None) -> float:
        previous = self._dataset_failures.get(dataset_name, {})
        consecutive_failures = int(previous.get("consecutive_failures") or 0) + 1
        backoff = self._failure_backoff_seconds(consecutive_failures)
        now = time.time()
        self._dataset_failures[dataset_name] = {
            "consecutive_failures": consecutive_failures,
            "last_error": str(exc) if exc else None,
            "last_failure_at": now,
            "last_success_at": previous.get("last_success_at"),
            "next_retry_at": now + backoff if backoff > 0 else 0.0,
        }
        return backoff

    def _backoff_all_datasets(self, reason: str) -> None:
        now = time.time()
        backoff = self._failure_backoff_seconds(1)
        for dataset_name in DATASET_REGISTRY:
            existing = self._dataset_failures.get(dataset_name, {})
            if self._is_dataset_backed_off(dataset_name):
                continue
            self._dataset_failures[dataset_name] = {
                "consecutive_failures": max(1, int(existing.get("consecutive_failures") or 0)),
                "last_error": reason,
                "last_failure_at": now,
                "last_success_at": existing.get("last_success_at"),
                "next_retry_at": now + backoff if backoff > 0 else 0.0,
            }

    def _failure_backoff_seconds(self, consecutive_failures: int) -> float:
        base_backoff = max(0, int(self._config.dataset_error_backoff_seconds))
        max_backoff = max(base_backoff, int(self._config.dataset_error_backoff_max_seconds))
        if base_backoff <= 0:
            return 0.0
        return float(min(max_backoff, base_backoff * (2 ** max(consecutive_failures - 1, 0))))

    def _dataset_failure_stats(self) -> dict[str, dict[str, Any]]:
        now = time.time()
        snapshot: dict[str, dict[str, Any]] = {}
        for dataset_name, failure in self._dataset_failures.items():
            consecutive_failures = int(failure.get("consecutive_failures") or 0)
            next_retry_at = float(failure.get("next_retry_at") or 0.0)
            if consecutive_failures <= 0 and not next_retry_at:
                continue
            snapshot[dataset_name] = {
                "consecutive_failures": consecutive_failures,
                "last_error": failure.get("last_error"),
                "last_failure_at": failure.get("last_failure_at"),
                "last_success_at": failure.get("last_success_at"),
                "next_retry_at": next_retry_at or None,
                "backoff_active": bool(next_retry_at and now < next_retry_at),
            }
        return snapshot

    def _latest_source_timestamp(self, data: list[dict]) -> float | None:
        latest: float | None = None
        for item in data:
            if not isinstance(item, dict):
                continue
            for field in ("updated_at", "created_at"):
                parsed = self._parse_timestamp(item.get(field))
                if parsed is not None and (latest is None or parsed > latest):
                    latest = parsed
        return latest

    def _parse_timestamp(self, value: Any) -> float | None:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        if hasattr(value, "timestamp"):
            try:
                return float(value.timestamp())
            except Exception:
                return None
        if isinstance(value, str):
            text = value.strip()
            if not text:
                return None
            try:
                return float(text)
            except ValueError:
                pass
            try:
                return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
            except ValueError:
                return None
        return None

    def _dataset_key(self, dataset_name: str) -> str:
        return f"dataset:{dataset_name}"

    def _dataset_item_key(self, dataset_name: str, entity_id: str) -> str:
        return f"dataset:{dataset_name}:id:{entity_id}"

    def _dataset_item_prefix(self, dataset_name: str) -> str:
        return f"dataset:{dataset_name}:id:"

    def _dataset_relation_key(self, dataset_name: str, field_name: str, field_value: str) -> str:
        return f"dataset:{dataset_name}:rel:{field_name}:{field_value}"

    def _dataset_relation_prefix(self, dataset_name: str) -> str:
        return f"dataset:{dataset_name}:rel:"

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
