# Orchestrator

This file explains how the orchestrator folder works, how data is loaded, what is kept in `L1`, `L2`, and the database, and what each file in this folder is responsible for.

## Overview

The orchestrator is the backend's data orchestration layer. It sits between the API/service code and Supabase, and it keeps frequently used data fast and consistent by combining:

- `L1` in-process memory cache
- `L2` shared Redis cache
- Supabase/Postgres as the source of truth
- A separate persistent cache path for LLM-generated text

It does not replace the database. It reduces repeated Supabase reads, normalizes rows, keeps item lookups fast, and refreshes stale data in the background.

The orchestrator manages two different cache domains:

1. Dataset cache
   Used for frequently read tables like symptoms, health issues, products, remedies, foods, blog posts, and doctors.
2. LLM cache
   Used for generated text such as rephrased symptom questions and recommendations intros.

## Dataset Tables Loaded By The Orchestrator

These tables are defined in `datasets.py` and loaded through `Orchestrator.get_dataset()`:

| Dataset name | DB table | Typical use |
| --- | --- | --- |
| `health_issues` | `health_issues` | Chat, catalog, recommendations |
| `symptoms` | `symptoms` | Chat, symptom matching, follow-up |
| `remedies` | `remedies` | Catalog, recommendations |
| `products` | `products` | Catalog, recommendations |
| `categories` | `categories` | Category lookup |
| `red_flags` | `red_flags` | Safety and escalation rules |
| `foods` | `foods` | Food guidance |
| `food_categories` | `food_categories` | Food catalog display |
| `disease_symptoms` | `disease_symptoms` | Health issue to symptom scoring |
| `food_symptoms` | `food_symptoms` | Food to symptom mapping |
| `health_issue_foods` | `health_issue_foods` | Health issue to food mapping |
| `blog_posts` | `blog_posts` | Blog endpoints |
| `videos` | `videos` | Video endpoints |
| `doctors` | `doctors` | Doctor listing |

These are the dataset tables the orchestrator prewarms, refreshes, and serves through cache-aware reads.

## What Stays Only In The Database

These tables are not loaded as orchestrator datasets:

- `chat_sessions`
- `chat_messages`
- `consultation_requests`
- `anonymous_submissions`
- `app_users`
- `auth_identities`
- `auth_sessions`
- `auth_audit_log`
- `auth_action_tokens`
- `app_runtime_config`
- `questions`

They are still stored and read from Supabase, but they do not live in the orchestrator dataset cache.

## Layer Definitions

### L1: In-process memory

Implemented by `InMemoryCache` in `memory_cache.py`.

Properties:

- fastest layer
- local to one backend process
- lost on restart
- uses fresh and stale windows
- evicts oldest entries when max size is exceeded

Default config:

- `ORCH_L1_TTL_SECONDS=300`
- `ORCH_L1_STALE_SECONDS=900`
- `ORCH_L1_MAX_ITEMS=4096`

### L2: Redis

Implemented by `RedisCache` in `redis_cache.py`.

Properties:

- shared across backend processes
- survives one process restart as long as Redis persists
- stores the same freshness metadata as L1
- optional, enabled only when `REDIS_URL` is configured

Default config:

- `ORCH_REDIS_PREFIX=ih`
- `REDIS_URL` must be present

### DB: Supabase / Postgres

This is the source of truth for application data.

Properties:

- persistent
- authoritative
- read when cache misses
- written directly by the storage layer

## What Is Stored Where

### Dataset cache residency

| Data type | L1 memory | L2 Redis | Supabase DB |
| --- | --- | --- | --- |
| Full dataset rows | Yes | Yes | Yes |
| Item-by-ID results | Yes | Yes | Derived from dataset tables |
| Negative item lookups | Yes | Yes | Not stored directly, only inferred |
| Dataset index by ID | Yes | No | No |
| Dataset failure/backoff metadata | Yes | No | No |
| Dataset last refresh metadata | Yes | No | No |

### LLM cache residency

| Data type | L1 memory | L2 Redis | Supabase DB |
| --- | --- | --- | --- |
| Generated response text | Yes | Yes | Yes, in `llm_cache` |
| LLM stats counters | Yes | No | No |
| DB backoff timestamp | Yes | No | No |

## Dataset Cache Path

Read order:

1. `L1` memory cache in `InMemoryCache`
2. `L2` Redis cache in `RedisCache`
3. Supabase table read

Behavior:

- fresh entries are returned immediately
- stale entries are still returned, but a background refresh is scheduled
- missing entries fall through to the next layer
- after a DB hit, the data is written back into both L1 and L2
- the orchestrator also builds an in-memory ID index for fast `get_by_id()` lookups

## LLM Cache Path

Read order:

1. `L1` memory cache
2. `L2` Redis cache
3. `llm_cache` table in Supabase
4. New OpenAI generation in `llm_service.py`
5. Static fallback text if generation is unavailable

Behavior:

- existing generated responses can survive restarts because they are persisted in the `llm_cache` table
- LLM cache stale entries can still be served
- dataset refresh scheduling exists for datasets, not for LLM responses

## Startup Flow

Application startup happens in `backend/app/main.py`:

1. Backend checks whether Supabase is reachable.
2. `get_orchestrator().startup(source_available=...)` is called.
3. Orchestrator optionally pings Redis.
4. If enabled, dataset prewarm starts.
5. If enabled, LLM cache prewarm loads top `llm_cache` rows into memory and Redis.
6. Background refresh thread starts.
7. `llm_service.prewarm_cache()` also runs in the background to generate missing common LLM entries.

If Supabase is down at startup, the orchestrator marks datasets as backed off and skips prewarming.

## Dataset Loading Flow

For an orchestrated table like `foods`:

1. Caller asks `get_orchestrator().get_dataset("foods")`.
2. Orchestrator looks for `dataset:foods` in L1.
3. If fresh or stale, it returns rows.
4. If stale, it also schedules refresh.
5. If L1 misses, it checks Redis.
6. If Redis hits, it promotes the value back into L1.
7. If both caches miss, it reads `foods` from Supabase.
8. The raw DB rows are normalized and sorted.
9. The full dataset is stored in both L1 and Redis.
10. A per-dataset in-memory index is built for item lookups.

## Single Item Lookup Flow

For `get_by_id("symptoms", "sym_123")`:

1. Check `dataset:symptoms:id:sym_123` in L1.
2. Check the same key in Redis.
3. If still missing, inspect the cached dataset index.
4. If no dataset is loaded yet, load the whole dataset first.
5. Cache the positive or negative result at item level.

Important detail:

- item-level lookups do not query Supabase directly
- they rely on dataset load plus in-memory indexing

## Fresh, Stale, And Miss

Both L1 and L2 use the same states:

- `fresh`: return immediately
- `stale`: return immediately, but the data is old enough that refresh should happen
- `miss`: ignore and fall through

For datasets:

- stale data is returned
- refresh is scheduled in the background

For LLM responses:

- stale data is returned
- no automatic background regeneration is scheduled by `LLMCache`

## Refresh Workflow

The refresh thread in `orchestrator.py` does two things:

- wakes on a timer using `ORCH_REFRESH_INTERVAL_SECONDS`
- wakes early when stale reads nudge it

It refreshes:

- either specific pending datasets
- or all registered datasets when no targeted refresh is pending

Refresh rules:

- only one refresh per dataset runs at a time
- per-dataset locks prevent duplicate DB loads
- small delays are used between refreshes to reduce burst pressure

## Invalidation Workflow

Invalidation is triggered by the Supabase storage layer after writes.

Examples:

- `create_entity("products", ...)`
- `update_entity("foods", ...)`
- `delete_entity("blog_posts", ...)`
- replacing `disease_symptoms`, `food_symptoms`, or `health_issue_foods`

When `invalidate_dataset(name)` runs:

1. Full dataset cache is removed from L1 and Redis.
2. Item-by-ID cache entries for that dataset are removed.
3. In-memory index is cleared.
4. Failure and meta snapshots are cleared.
5. The next read starts from the DB again.

## Failure Handling

Dataset loading includes:

- transient retry for network-like errors
- exponential backoff after repeated failures
- per-dataset failure state and next retry timestamp

LLM cache DB access includes:

- DB backoff when the `llm_cache` table read/write fails
- serving memory or Redis if already available
- falling back to generated or static text when needed

## Monitoring

`GET /health/cache` exposes:

- dataset hit and miss stats
- dataset counts
- last refresh timestamps
- source updated timestamps
- failure and backoff state
- Redis health
- LLM cache stats

## Configuration Map

Dataset and cache controls from `config.py`:

- `REDIS_URL`
- `ORCH_REDIS_PREFIX`
- `ORCH_L1_TTL_SECONDS`
- `ORCH_L1_STALE_SECONDS`
- `ORCH_L1_MAX_ITEMS`
- `ORCH_REFRESH_INTERVAL_SECONDS`
- `ORCH_DATASET_ERROR_BACKOFF_SECONDS`
- `ORCH_DATASET_ERROR_BACKOFF_MAX_SECONDS`
- `ORCH_PREWARM_DATASETS`
- `ORCH_PREWARM_LLM`
- `ORCH_PREWARM_BLOCKING`

LLM cache controls:

- `LLM_CACHE_TTL_SECONDS`
- `LLM_CACHE_STALE_SECONDS`
- `LLM_CACHE_PREWARM_LIMIT`
- `LLM_CACHE_DB_BACKOFF_SECONDS`

## File-By-File Workflow

### `__init__.py`

Purpose:

- provides lazy access to `Orchestrator` and `get_orchestrator`
- keeps import paths simple for the rest of the app

Workflow:

1. Another module imports `from app.orchestrator import get_orchestrator`.
2. `__getattr__` lazily imports `orchestrator.py`.
3. The singleton creator becomes available without loading everything earlier than needed.

### `config.py`

Purpose:

- centralizes orchestrator environment settings in `OrchestratorConfig`

What it controls:

- Redis connection and key prefix
- L1 TTL, stale window, and max size
- refresh interval
- dataset failure backoff
- whether dataset and LLM prewarm should run
- LLM cache TTL, stale window, prewarm limit, and DB backoff

Workflow:

1. `Orchestrator()` creates a config object on startup.
2. The rest of the folder reads timing and feature flags from that object.

### `datasets.py`

Purpose:

- defines which tables are orchestrated
- normalizes raw Supabase rows into consistent Python structures
- sorts datasets into stable order

Main parts:

- helper coercers such as `_text_list`, `_dict_list`, `_coerce_bool`
- per-table normalizers
- per-table sort keys
- `DatasetDefinition`
- `DATASET_DEFINITIONS`
- `DATASET_REGISTRY`

Workflow:

1. Orchestrator loads raw rows from Supabase.
2. The matching `DatasetDefinition` is selected.
3. The table-specific normalizer cleans arrays, dicts, flags, status values, and numbers.
4. The optional sort key orders the dataset consistently.
5. The cleaned dataset is cached and indexed.

Important note:

- this file is the answer to "which tables are loaded by the orchestrator?"

### `memory_cache.py`

Purpose:

- implements the local `L1` cache used by dataset and LLM paths

Key concepts:

- `CacheStatus`: `fresh`, `stale`, `miss`
- `CacheEntry`: value plus timestamps
- `CacheResult`: what a read returns

Workflow:

1. `get(key)` checks whether an entry is still fresh.
2. If the fresh window is over but stale window remains, it returns `stale`.
3. If both windows are over, it removes the entry and returns `miss`.
4. `set(...)` stores the value and timestamps.
5. Oldest entries are evicted when `max_items` is exceeded.

Why it matters:

- it makes hot reads nearly free inside one backend process
- it supports stale-while-revalidate behavior

### `redis_cache.py`

Purpose:

- implements the shared `L2` cache

What it stores:

- value
- `found` flag
- `fetched_at`
- `expires_at`
- `stale_at`

Workflow:

1. `get(key)` fetches JSON from Redis and reconstructs cache state.
2. `set(...)` writes the payload with a Redis TTL equal to fresh plus stale window.
3. `invalidate(key)` removes a single key.
4. `invalidate_prefix(prefix)` scans and deletes matching keys.
5. `ping()` is used for health checks and startup logging.

Why it matters:

- multiple app instances can share warm cache state
- restarts do not immediately force every read back to Supabase

### `llm_cache.py`

Purpose:

- manages persistent caching for generated LLM text

This file is separate because generated text has different needs from dataset rows:

- it should persist in the database
- it is keyed by prompt inputs, not table IDs
- it can be prewarmed from a dedicated cache table

Read workflow:

1. Build an internal key like `llm:<cache_key>`.
2. Check L1 memory cache.
3. Check L2 Redis cache.
4. If DB access is allowed, read from Supabase `llm_cache`.
5. If found in DB, promote back to L1 and Redis.
6. If not found, return `None` so `llm_service.py` can generate or fall back.

Write workflow:

1. `set(...)` writes generated text to L1.
2. Writes the same response to Redis.
3. Upserts into the `llm_cache` table with expiry metadata.

Other responsibilities:

- hit, miss, error, and fallback stats
- DB backoff when cache-table queries fail
- prewarming top cache entries by `hit_count`

### `orchestrator.py`

Purpose:

- this is the main coordinator for dataset caching, refresh, indexing, invalidation, and stats

Main objects created in `Orchestrator.__init__`:

- Supabase store
- dataset L1 cache
- shared Redis cache
- LLM cache object
- in-memory dataset ID index
- dataset failure tracker
- dataset metadata snapshot
- background refresh controls and locks

Main workflow on startup:

1. Create caches and helper state.
2. Ping Redis if enabled.
3. If Supabase is unavailable, back off datasets.
4. Optionally prewarm datasets and LLM cache.
5. Start the background refresh thread.

Main workflow for `get_dataset(name)`:

1. Check L1 dataset cache.
2. Check Redis if L1 misses.
3. If stale data is returned, schedule background refresh.
4. If both caches miss, load the dataset from Supabase.
5. Normalize and sort rows using `datasets.py`.
6. Save results to L1 and Redis.
7. Build the in-memory ID index.

Main workflow for `get_by_id(name, id)`:

1. Check item-level L1 cache.
2. Check item-level Redis cache.
3. If whole dataset is already cached, use the in-memory index.
4. Otherwise force dataset load.
5. Cache the item result, including "not found" results.

Main workflow for refresh:

1. Background thread wakes periodically or when nudged.
2. Pending dataset names are collected.
3. Each dataset refresh runs only if not already inflight.
4. Per-dataset locks prevent duplicate loads.
5. New DB rows replace cached rows and rebuild the index.

Main workflow for invalidation:

1. Remove dataset-level cache entries.
2. Remove item-level cache entries for the same dataset.
3. Drop the in-memory dataset index.
4. Clear failure and metadata snapshots.

Main workflow for resilience:

- transient load errors are retried
- repeated failures create exponential backoff
- success clears failure state
- stats are exposed through `get_stats()`

## How This Folder Connects To The Rest Of The App

### `backend/app/main.py`

Purpose:

- starts and stops the orchestrator with the FastAPI app lifecycle

Workflow:

1. Checks Supabase connectivity.
2. Calls `get_orchestrator().startup(...)`.
3. Schedules LLM prewarm.
4. Exposes `/health/cache` using orchestrator stats.
5. Calls `shutdown()` on app shutdown.

### `backend/app/services/storage/supabase_store.py`

Purpose:

- bridges CRUD operations to the orchestrator

Workflow:

1. Reads of orchestrated entities use `get_dataset()` or `get_by_id()`.
2. Writes go directly to Supabase.
3. After writes, matching dataset cache is invalidated.

This is why admin edits show up after the next cache miss instead of staying stale forever.

### `backend/app/services/llm_service.py`

Purpose:

- consumes `LLMCache` for natural-language response generation

Workflow:

1. Ask `llm_cache` for a prepared response.
2. If missing, call OpenAI.
3. Save the generated response back through `llm_cache`.
4. If generation fails, return a static fallback.
5. On startup, prewarm existing `llm_cache` rows and generate missing common entries in the background.

## Quick Mental Model

If you want one simple model for this folder:

- `datasets.py` defines what can be cached
- `memory_cache.py` is local fast storage
- `redis_cache.py` is shared fast storage
- `llm_cache.py` is persistent generated-text caching
- `orchestrator.py` coordinates reads, refresh, invalidation, and health
- `main.py`, `supabase_store.py`, and `llm_service.py` are the main outside callers
