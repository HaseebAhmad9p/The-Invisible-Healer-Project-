"""
Runtime policy configuration service.

Stores and retrieves configurable runtime policies from Supabase so behavior
can be adjusted without code changes or deploy restarts.
"""
from __future__ import annotations

import logging
import os
import time
from datetime import datetime
from typing import Any

from .storage.supabase_store import get_supabase_store

logger = logging.getLogger(__name__)

_CACHE_TTL_SECONDS = max(5, int(os.getenv("RUNTIME_CONFIG_CACHE_TTL_SECONDS", "30")))
_POLICY_KEY = "followup_policy"

_DEFAULT_POLICY = {
    "max_depth": max(1, int(os.getenv("FOLLOWUP_MAX_DEPTH", "40"))),
    "target_word_limit": max(120, min(int(os.getenv("FOLLOWUP_MAX_WORDS", "300")), 350)),
    "hard_word_limit": max(
        max(120, min(int(os.getenv("FOLLOWUP_MAX_WORDS", "300")), 350)),
        min(int(os.getenv("FOLLOWUP_MAX_WORDS_HARD", "350")), 350),
    ),
    "enable_clarifying_fallback": True,
    "enable_repeat_escalation": True,
    "enable_suggestions": True,
}

_cache: dict[str, Any] = {
    "loaded_at": 0.0,
    "policy": None,
}


def _sanitize_policy(payload: dict[str, Any]) -> dict[str, Any]:
    policy = {**_DEFAULT_POLICY, **(payload or {})}

    max_depth = int(policy.get("max_depth", _DEFAULT_POLICY["max_depth"]))
    max_depth = max(1, min(max_depth, 50))

    target_word_limit = int(policy.get("target_word_limit", _DEFAULT_POLICY["target_word_limit"]))
    target_word_limit = max(120, min(target_word_limit, 350))

    hard_word_limit = int(policy.get("hard_word_limit", _DEFAULT_POLICY["hard_word_limit"]))
    hard_word_limit = max(target_word_limit, min(hard_word_limit, 350))

    enable_clarifying_fallback = bool(policy.get("enable_clarifying_fallback", True))
    enable_repeat_escalation = bool(policy.get("enable_repeat_escalation", True))
    enable_suggestions = bool(policy.get("enable_suggestions", True))

    return {
        "max_depth": max_depth,
        "target_word_limit": target_word_limit,
        "hard_word_limit": hard_word_limit,
        "enable_clarifying_fallback": enable_clarifying_fallback,
        "enable_repeat_escalation": enable_repeat_escalation,
        "enable_suggestions": enable_suggestions,
    }


def get_followup_policy(force_refresh: bool = False) -> dict[str, Any]:
    now = time.time()
    cached_policy = _cache.get("policy")
    if (
        not force_refresh
        and cached_policy
        and (now - float(_cache.get("loaded_at") or 0.0)) < _CACHE_TTL_SECONDS
    ):
        return dict(cached_policy)

    try:
        store = get_supabase_store()
        response = (
            store.client.table("app_runtime_config")
            .select("value_json,updated_at")
            .eq("key", _POLICY_KEY)
            .limit(1)
            .execute()
        )
        row = (response.data or [None])[0]
        value_json = (row or {}).get("value_json")
        updated_at = (row or {}).get("updated_at")

        policy = _sanitize_policy(value_json if isinstance(value_json, dict) else {})
        policy["updated_at"] = updated_at
        _cache["policy"] = policy
        _cache["loaded_at"] = now
        return dict(policy)
    except Exception as exc:
        logger.warning("Failed to load runtime follow-up policy; using defaults: %s", exc)
        fallback = _sanitize_policy({})
        fallback["updated_at"] = None
        _cache["policy"] = fallback
        _cache["loaded_at"] = now
        return dict(fallback)


def update_followup_policy(partial_payload: dict[str, Any]) -> dict[str, Any]:
    current = get_followup_policy(force_refresh=True)
    merged = {**current, **(partial_payload or {})}
    sanitized = _sanitize_policy(merged)

    store = get_supabase_store()
    now_iso = datetime.utcnow().isoformat()
    store.client.table("app_runtime_config").upsert(
        {
            "key": _POLICY_KEY,
            "value_json": sanitized,
            "updated_at": now_iso,
        },
        on_conflict="key",
    ).execute()

    refreshed = dict(sanitized)
    refreshed["updated_at"] = now_iso
    _cache["policy"] = refreshed
    _cache["loaded_at"] = time.time()
    return refreshed
