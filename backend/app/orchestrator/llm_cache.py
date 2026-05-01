from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
import time
from typing import Optional

from ..core.database import get_supabase_client
from .config import OrchestratorConfig
from .memory_cache import CacheStatus, InMemoryCache
from .redis_cache import RedisCache

logger = logging.getLogger(__name__)


class LLMCache:
    def __init__(self, memory_cache: InMemoryCache, redis_cache: RedisCache, config: OrchestratorConfig) -> None:
        self._memory = memory_cache
        self._redis = redis_cache
        self._config = config
        self._stats = {
            "memory_hits": 0,
            "redis_hits": 0,
            "db_hits": 0,
            "misses": 0,
            "llm_calls": 0,
            "fallback_used": 0,
            "errors": 0,
            "stale_served": 0,
        }
        self._db_backoff_until = 0.0

    def _key(self, cache_key: str) -> str:
        return f"llm:{cache_key}"

    def _db_available(self) -> bool:
        return time.time() >= self._db_backoff_until

    def _mark_db_failure(self, exc: Exception) -> None:
        self._stats["errors"] += 1
        backoff = max(0, self._config.llm_db_backoff_seconds)
        if backoff > 0:
            self._db_backoff_until = time.time() + backoff
            logger.warning("LLM cache DB disabled for %ss due to error: %s", backoff, exc)

    def _parse_timestamp(self, value: object) -> datetime | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
        text = str(value).strip()
        if not text:
            return None
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
            return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            return None

    def _is_expired(self, expires_at: object) -> bool:
        parsed = self._parse_timestamp(expires_at)
        if parsed is None:
            return False
        return parsed <= datetime.now(timezone.utc)

    def get(self, cache_key: str) -> Optional[str]:
        key = self._key(cache_key)
        result = self._memory.get(key)
        if result.status != CacheStatus.miss:
            self._stats["memory_hits"] += 1
            if result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
            return result.value if result.found else None

        result = self._redis.get(key)
        if result.status != CacheStatus.miss:
            self._stats["redis_hits"] += 1
            if result.status == CacheStatus.stale:
                self._stats["stale_served"] += 1
            self._memory.set(
                key,
                result.value,
                ttl_seconds=self._config.llm_ttl_seconds,
                stale_seconds=self._config.llm_stale_seconds,
                found=result.found,
            )
            return result.value if result.found else None

        if not self._db_available():
            self._stats["misses"] += 1
            return None

        db_result = self._get_from_db(cache_key)
        if db_result is not None:
            self._stats["db_hits"] += 1
            self._memory.set(
                key,
                db_result,
                ttl_seconds=self._config.llm_ttl_seconds,
                stale_seconds=self._config.llm_stale_seconds,
                found=True,
            )
            self._redis.set(
                key,
                db_result,
                ttl_seconds=self._config.llm_ttl_seconds,
                stale_seconds=self._config.llm_stale_seconds,
                found=True,
            )
            return db_result

        self._stats["misses"] += 1
        return None

    def peek(self, cache_key: str) -> bool:
        key = self._key(cache_key)
        result = self._memory.get(key)
        if result.status != CacheStatus.miss:
            return bool(result.found)

        result = self._redis.get(key)
        if result.status != CacheStatus.miss:
            self._memory.set(
                key,
                result.value,
                ttl_seconds=self._config.llm_ttl_seconds,
                stale_seconds=self._config.llm_stale_seconds,
                found=result.found,
            )
            return bool(result.found)
        return False

    def set(
        self,
        cache_key: str,
        response: str,
        cache_type: str,
        health_issue_name: Optional[str] = None,
        symptom_name: Optional[str] = None,
    ) -> None:
        key = self._key(cache_key)
        self._memory.set(
            key,
            response,
            ttl_seconds=self._config.llm_ttl_seconds,
            stale_seconds=self._config.llm_stale_seconds,
            found=True,
        )
        self._redis.set(
            key,
            response,
            ttl_seconds=self._config.llm_ttl_seconds,
            stale_seconds=self._config.llm_stale_seconds,
            found=True,
        )
        self._save_to_db(cache_key, cache_type, response, health_issue_name, symptom_name)

    def record_llm_call(self) -> None:
        self._stats["llm_calls"] += 1

    def record_fallback(self) -> None:
        self._stats["fallback_used"] += 1

    def record_error(self) -> None:
        self._stats["errors"] += 1

    def stats(self) -> dict:
        return {
            **self._stats,
            "memory_cache_size": self._memory.size(),
            "redis_enabled": self._redis.enabled,
            "db_available": self._db_available(),
            "db_backoff_until": self._db_backoff_until or None,
        }

    def clear(self) -> None:
        self._memory.clear()
        self._redis.invalidate_prefix("llm:")
        for key in self._stats:
            self._stats[key] = 0
        self._db_backoff_until = 0.0

    def prewarm(self) -> int:
        if self._config.llm_prewarm_limit <= 0:
            return 0
        try:
            client = get_supabase_client()
            response = (
                client.table("llm_cache")
                .select("cache_key,response,expires_at")
                .order("hit_count", desc=True)
                .limit(self._config.llm_prewarm_limit)
                .execute()
            )
            entries = response.data or []
        except Exception as exc:
            self._mark_db_failure(exc)
            return 0

        warmed = 0
        for entry in entries:
            if self._is_expired(entry.get("expires_at")):
                continue
            cache_key = entry.get("cache_key")
            response_text = entry.get("response")
            if not cache_key or response_text is None:
                continue
            key = self._key(cache_key)
            self._memory.set(
                key,
                response_text,
                ttl_seconds=self._config.llm_ttl_seconds,
                stale_seconds=self._config.llm_stale_seconds,
                found=True,
            )
            self._redis.set(
                key,
                response_text,
                ttl_seconds=self._config.llm_ttl_seconds,
                stale_seconds=self._config.llm_stale_seconds,
                found=True,
            )
            warmed += 1
        return warmed

    def _get_from_db(self, cache_key: str) -> Optional[str]:
        if not self._db_available():
            return None
        try:
            client = get_supabase_client()
            response = (
                client.table("llm_cache")
                .select("response,hit_count,expires_at")
                .eq("cache_key", cache_key)
                .limit(1)
                .execute()
            )
            if not response.data:
                return None

            entry = response.data[0]
            if self._is_expired(entry.get("expires_at")):
                try:
                    client.table("llm_cache").delete().eq("cache_key", cache_key).execute()
                except Exception:
                    pass
                return None

            hit_count = int(entry.get("hit_count") or 0) + 1
            client.table("llm_cache").update({"hit_count": hit_count}).eq("cache_key", cache_key).execute()
            return entry.get("response")
        except Exception as exc:
            self._mark_db_failure(exc)
        return None

    def _save_to_db(
        self,
        cache_key: str,
        cache_type: str,
        response: str,
        health_issue_name: Optional[str],
        symptom_name: Optional[str],
    ) -> None:
        if not self._db_available():
            return
        try:
            client = get_supabase_client()
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=self._config.llm_ttl_seconds)
            client.table("llm_cache").upsert(
                {
                    "cache_key": cache_key,
                    "cache_type": cache_type,
                    "response": response,
                    "health_issue_name": health_issue_name,
                    "symptom_name": symptom_name,
                    "expires_at": expires_at.isoformat(),
                },
                on_conflict="cache_key",
            ).execute()
        except Exception as exc:
            self._mark_db_failure(exc)
