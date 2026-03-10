from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any
from collections import OrderedDict
import threading
import time


class CacheStatus(str, Enum):
    fresh = "fresh"
    stale = "stale"
    miss = "miss"


@dataclass
class CacheEntry:
    value: Any
    fetched_at: float
    expires_at: float
    stale_at: float
    found: bool = True


@dataclass
class CacheResult:
    status: CacheStatus
    value: Any | None = None
    found: bool = True


class InMemoryCache:
    def __init__(self, max_items: int = 2048) -> None:
        self._max_items = max_items
        self._entries: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: str) -> CacheResult:
        now = time.time()
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return CacheResult(status=CacheStatus.miss, value=None, found=True)

            if now <= entry.expires_at:
                self._entries.move_to_end(key)
                return CacheResult(status=CacheStatus.fresh, value=entry.value, found=entry.found)

            if now <= entry.stale_at:
                self._entries.move_to_end(key)
                return CacheResult(status=CacheStatus.stale, value=entry.value, found=entry.found)

            self._entries.pop(key, None)
            return CacheResult(status=CacheStatus.miss, value=None, found=True)

    def set(self, key: str, value: Any, ttl_seconds: int, stale_seconds: int, found: bool = True) -> None:
        now = time.time()
        entry = CacheEntry(
            value=value,
            fetched_at=now,
            expires_at=now + ttl_seconds,
            stale_at=now + ttl_seconds + stale_seconds,
            found=found,
        )
        with self._lock:
            self._entries[key] = entry
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_items:
                self._entries.popitem(last=False)

    def invalidate(self, key: str) -> None:
        with self._lock:
            self._entries.pop(key, None)

    def invalidate_prefix(self, prefix: str) -> int:
        removed = 0
        with self._lock:
            for key in list(self._entries.keys()):
                if key.startswith(prefix):
                    self._entries.pop(key, None)
                    removed += 1
        return removed

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def size(self) -> int:
        with self._lock:
            return len(self._entries)
