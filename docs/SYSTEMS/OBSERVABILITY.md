# Observability and Health

## Purpose

This document describes how the system is observed and monitored using health endpoints and cache statistics.

## What We Implemented

- Health endpoints for status, DB connectivity, and cache stats.
- Orchestrator stats for dataset caching and LLM caching.

## How It Works

Health endpoints:
- `GET /health` returns a basic status.
- `GET /health/db` checks Supabase connectivity.
- `GET /health/cache` returns cache stats and Redis health.

Cache stats include:
- L1 hit count
- L2 hit count
- DB hit count
- miss count
- stale served count
- dataset counts and refresh timestamps
- LLM cache stats (memory hits, Redis hits, DB hits, LLM calls, fallbacks)

## Why It Exists

- Ensures operational visibility without external tooling.
- Provides a quick signal for cache effectiveness.
- Helps tune TTLs and prewarm sizes.

## Key Files

- `backend/app/main.py` (health endpoints)
- `backend/app/orchestrator/orchestrator.py` (stats)
- `backend/app/orchestrator/llm_cache.py` (LLM stats)
