# Cache Orchestrator (L1/L2/L3)

## Purpose

The orchestrator centralizes cache behavior for reference data and provides a multi-level caching strategy that makes the database the last priority for reads. It also supports stale-while-revalidate, background refresh, and prewarming.

## What We Implemented

- L1 in-memory cache with TTL and stale window.
- L2 Redis cache with TTL and stale window.
- L3 database fallback via Supabase.
- Dataset registry to control cached tables.
- Background refresh loop for datasets.
- Prewarm support for datasets and LLM cache.
- Cache stats exposed via `/health/cache`.

## How It Works

### Hierarchy

```
Request
  -> L1 memory cache
  -> L2 Redis cache
  -> L3 database (Supabase)
```

### Stale-While-Revalidate

```
If L1/L2 entry is stale:
  - return stale data immediately
  - trigger background refresh
```

### Dataset Registry

The orchestrator only caches datasets explicitly listed in the registry:
- health_issues
- symptoms
- remedies
- products
- categories
- red_flags
- foods
- food_categories
- disease_symptoms
- food_symptoms
- health_issue_foods

### Background Refresh

A background thread refreshes each dataset on a configurable interval. This ensures datasets remain warm even under low traffic.

### Prewarm

On startup, the orchestrator can load datasets and LLM cache entries. This reduces cold start latency.

## Why It Exists

- Read-heavy workloads should not hammer the database.
- Cache misses are expensive at scale.
- L1 and L2 caches allow the system to scale horizontally.
- Stale-while-revalidate avoids user-visible latency spikes.
- A central orchestrator avoids duplicated caching logic in each service.

## Read Flow Diagram

```
get_dataset(name)
  -> L1 hit? return
  -> L2 hit? populate L1, return
  -> DB hit? populate L1 + L2, return
  -> miss? return empty list
```

## Invalidation Flow

```
Admin write
 -> Supabase store update
 -> invalidate_dataset(name)
 -> L1/L2 entries removed
```

## Key Files

- `backend/app/orchestrator/orchestrator.py`
- `backend/app/orchestrator/memory_cache.py`
- `backend/app/orchestrator/redis_cache.py`
- `backend/app/orchestrator/datasets.py`
- `backend/app/orchestrator/config.py`

## Configuration

- REDIS_URL
- ORCH_REDIS_PREFIX
- ORCH_L1_TTL_SECONDS
- ORCH_L1_STALE_SECONDS
- ORCH_L1_MAX_ITEMS
- ORCH_REFRESH_INTERVAL_SECONDS
- ORCH_PREWARM_DATASETS

## Notes

- Redis is optional; if missing, L1 and L3 remain active.
- Cache stats are available at `/health/cache`.
