# LLM System and Cache

## Purpose

The LLM system rephrases questions and formats responses in a friendly, natural tone. It does not generate new medical knowledge. All medical content comes from the database. The LLM output is cached using the same L1/L2/L3 strategy as other datasets.

## What We Implemented

- LLM service that rephrases symptom checks and follow-up questions.
- Unified LLM cache in the orchestrator with L1/L2/L3.
- LLM cache prewarm based on hit counts.
- Static fallback responses if LLM fails.
- Cache statistics for monitoring.

## How It Works

LLM cache flow:

```
LLM request
  -> L1 hit? return
  -> L2 hit? return and populate L1
  -> DB hit? return and populate L1/L2
  -> LLM call -> save to L1/L2/DB
  -> fallback if LLM fails
```

The LLM is only called when:
- No cache entry exists in L1/L2/DB.
- The request is not a known fallback.

### Rephrase Functions

- Symptom check rephrase
- Follow-up question rephrase
- Recommendation formatting

Each response is cached with a deterministic key based on:
- cache type
- health issue name
- symptom name
- question content

## Why It Exists

- Improves user experience by making questions feel human.
- Keeps medical content safe by limiting LLM scope.
- Reduces latency and cost with aggressive caching.
- Provides consistent responses over time.

## Key Files

- `backend/app/services/llm_service.py`
- `backend/app/orchestrator/llm_cache.py`

## Configuration

- OPENAI_API_KEY
- LLM_MODEL
- LLM_TEMPERATURE
- LLM_CACHE_TTL_SECONDS
- LLM_CACHE_STALE_SECONDS
- LLM_CACHE_PREWARM_LIMIT

## Fallback Behavior

If the LLM API call fails:
- The system returns a static, safe response.
- The error is tracked in cache stats.

## Observability

LLM cache stats include:
- memory_hits
- redis_hits
- db_hits
- llm_calls
- fallback_used
- errors
