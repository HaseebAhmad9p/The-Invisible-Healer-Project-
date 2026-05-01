from __future__ import annotations

import json
import logging
import time
from typing import Any, Optional

import redis

from .memory_cache import CacheResult, CacheStatus

logger = logging.getLogger(__name__)


class RedisCache:
    def __init__(self, redis_url: str, prefix: str, enabled: bool) -> None:
        self._redis_url = redis_url
        self._prefix = prefix.strip(":")
        self._enabled = enabled and bool(redis_url)
        self._client: Optional[redis.Redis] = None

    @property
    def enabled(self) -> bool:
        return self._enabled

    def _get_client(self) -> Optional[redis.Redis]:
        if not self._enabled:
            return None
        if self._client is None:
            self._client = redis.Redis.from_url(
                self._redis_url,
                decode_responses=True,
                socket_timeout=1,
                socket_connect_timeout=1,
                retry_on_timeout=True,
            )
        return self._client

    def _full_key(self, key: str) -> str:
        return f"{self._prefix}:{key}" if self._prefix else key

    def ping(self) -> bool:
        client = self._get_client()
        if client is None:
            return False
        try:
            return bool(client.ping())
        except Exception as exc:
            logger.error("Redis ping failed: %s", exc)
            return False

    def get(self, key: str) -> CacheResult:
        client = self._get_client()
        if client is None:
            return CacheResult(status=CacheStatus.miss, value=None, found=True)

        try:
            raw = client.get(self._full_key(key))
            if raw is None:
                return CacheResult(status=CacheStatus.miss, value=None, found=True)
            payload = json.loads(raw)
        except Exception as exc:
            logger.error("Redis get failed: %s", exc)
            return CacheResult(status=CacheStatus.miss, value=None, found=True)

        now = time.time()
        expires_at = payload.get("expires_at", 0)
        stale_at = payload.get("stale_at", 0)
        found = payload.get("found", True)
        value = payload.get("value")

        if now <= expires_at:
            return CacheResult(status=CacheStatus.fresh, value=value, found=found)
        if now <= stale_at:
            return CacheResult(status=CacheStatus.stale, value=value, found=found)
        return CacheResult(status=CacheStatus.miss, value=None, found=True)

    def set(self, key: str, value: Any, ttl_seconds: int, stale_seconds: int, found: bool = True) -> None:
        client = self._get_client()
        if client is None:
            return
        now = time.time()
        payload = {
            "value": value,
            "found": found,
            "fetched_at": now,
            "expires_at": now + ttl_seconds,
            "stale_at": now + ttl_seconds + stale_seconds,
        }
        ttl = max(1, ttl_seconds + stale_seconds)
        try:
            client.setex(self._full_key(key), ttl, json.dumps(payload, default=str))
        except Exception as exc:
            logger.error("Redis set failed: %s", exc)

    def invalidate(self, key: str) -> None:
        client = self._get_client()
        if client is None:
            return
        try:
            client.delete(self._full_key(key))
        except Exception as exc:
            logger.error("Redis delete failed: %s", exc)

    def invalidate_prefix(self, prefix: str) -> int:
        client = self._get_client()
        if client is None:
            return 0
        removed = 0
        pattern = self._full_key(f"{prefix}*")
        try:
            for key in client.scan_iter(match=pattern, count=500):
                client.delete(key)
                removed += 1
        except Exception as exc:
            logger.error("Redis prefix delete failed: %s", exc)
        return removed

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:
                pass
            self._client = None
