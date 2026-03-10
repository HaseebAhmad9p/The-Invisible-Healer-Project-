# Orchestrator Cache Layer (L1/L2/L3 + LLM)

## Purpose

The orchestrator centralizes read access for reference data (health issues, symptoms, remedies, products, and link tables). It loads data once, keeps it hot in memory and Redis, and falls back to the database only when needed. It also unifies LLM cache behavior with the same multi-level strategy.

Goals:
- Keep the database as the last priority (L3).
- Serve most reads from memory (L1) or Redis (L2).
- Use short TTLs with stale-while-revalidate for low latency.
- Prewarm caches on startup and refresh in the background.
- Invalidate caches immediately on writes.

## Cache Hierarchy

```
Request
  ├─ L1: In-memory (per process)
  ├─ L2: Redis (shared)
  └─ L3: Database (Supabase/Postgres)
```

If L1 or L2 returns a stale entry, it is served immediately and refreshed in the background.

## Data Flow (Reference Datasets)

```
GET dataset
  ├─ L1 hit -> return
  ├─ L2 hit -> populate L1 -> return
  ├─ DB hit -> populate L1 + L2 -> return
  └─ miss -> return empty list
```

Stale path:
- If L1/L2 returns stale data, serve it and schedule a refresh.

## LLM Cache Flow

```
GET LLM response
  ├─ L1 hit -> return
  ├─ L2 hit -> populate L1 -> return
  ├─ DB hit -> populate L1 + L2 -> return
  ├─ LLM call -> save to L1 + L2 + DB -> return
  └─ fallback -> return static response
```

## Implementation Overview

Files:
- `backend/app/orchestrator/orchestrator.py`: orchestration, background refresh, stats.
- `backend/app/orchestrator/memory_cache.py`: L1 cache with TTL + stale window.
- `backend/app/orchestrator/redis_cache.py`: L2 cache with TTL + stale window.
- `backend/app/orchestrator/llm_cache.py`: unified L1/L2/DB LLM cache.
- `backend/app/orchestrator/datasets.py`: dataset registry and IDs.
- `backend/app/orchestrator/config.py`: environment-driven configuration.

Read paths in the app now call the orchestrator rather than querying Supabase directly.

## Invalidation

Write operations in `SupabaseStore` invalidate the relevant dataset cache:
- Entity creates/updates/deletes invalidate the matching dataset.
- Link table changes invalidate `disease_symptoms`, `food_symptoms`, or `health_issue_foods`.

This keeps caches consistent without long waits for TTL expiration.

## Background Refresh and Prewarm

- `ORCH_REFRESH_INTERVAL_SECONDS` controls a background refresh loop.
- `ORCH_PREWARM_DATASETS` and `ORCH_PREWARM_LLM` preload caches on startup.
- LLM prewarm loads the hottest cache entries by hit count.

## Configuration

Environment variables:
- `REDIS_URL`: Redis connection string for L2.
- `ORCH_REDIS_PREFIX`: Redis key prefix (default `ih`).
- `ORCH_L1_TTL_SECONDS`: L1 TTL (default 300).
- `ORCH_L1_STALE_SECONDS`: L1 stale window (default 900).
- `ORCH_L1_MAX_ITEMS`: L1 max items (default 4096).
- `ORCH_REFRESH_INTERVAL_SECONDS`: background refresh interval (default 300).
- `ORCH_PREWARM_DATASETS`: preload datasets (default true).
- `ORCH_PREWARM_LLM`: preload LLM cache (default true).
- `LLM_CACHE_TTL_SECONDS`: LLM cache TTL (default 86400).
- `LLM_CACHE_STALE_SECONDS`: LLM stale window (default 604800).
- `LLM_CACHE_PREWARM_LIMIT`: number of LLM entries to prewarm (default 2000).

## Health and Observability

Endpoint:
- `GET /health/cache` returns cache hit/miss stats and dataset counts.

Metrics to watch:
- L1/L2 hit ratios
- DB hit count
- stale served count
- Redis health status

## Operational Notes

- L1 is per process; L2 provides cross-instance sharing.
- If Redis is unavailable, the orchestrator continues with L1 + DB.
- TTLs should stay short to limit staleness; stale window keeps latency low.
- Writes invalidate caches so data stays fresh even with short TTLs.
