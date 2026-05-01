# Deployment and Configuration

## Purpose

This document explains how the system is deployed and configured in development and production. It includes environment variables, runtime services, and operational notes.

## What We Built

- Frontend deployments for chatbot and admin.
- Backend deployment for API and orchestration.
- Optional Redis deployment for shared cache.
- Supabase as managed database and storage.
- OpenAI integration for LLM rephrasing.

## How It Works

Production topology:

```
Users
 -> CDN
 -> Chatbot UI (static)
 -> Admin UI (static)
 -> Backend API (FastAPI)
 -> Redis (L2 cache)
 -> Supabase (Postgres + Storage)
 -> OpenAI API
```

Development topology:

```
Browser
 -> Vite dev server (chatbot/admin)
 -> FastAPI dev server
 -> Supabase (remote)
 -> Redis (optional local)
```

## Environment Variables

Backend:
- SUPABASE_URL
- SUPABASE_KEY
- OPENAI_API_KEY
- LLM_MODEL (default gpt-4o-mini)
- LLM_TEMPERATURE
- ALLOWED_ORIGINS

Orchestrator:
- REDIS_URL
- ORCH_REDIS_PREFIX
- ORCH_L1_TTL_SECONDS
- ORCH_L1_STALE_SECONDS
- ORCH_L1_MAX_ITEMS
- ORCH_REFRESH_INTERVAL_SECONDS
- ORCH_PREWARM_DATASETS
- ORCH_PREWARM_LLM
- LLM_CACHE_TTL_SECONDS
- LLM_CACHE_STALE_SECONDS
- LLM_CACHE_PREWARM_LIMIT

Frontend (chatbot):
- VITE_API_URL

Frontend (admin):
- VITE_ADMIN_API_BASE_URL
- VITE_SUPABASE_URL
- VITE_SUPABASE_ANON_KEY

## Why These Choices

- Redis provides shared cache across backend instances.
- Supabase provides a managed Postgres with built-in storage.
- The backend handles all critical business logic and caching.
- The UI layers are static and can be served from a CDN.

## Startup and Health

Backend startup:
- Validates Supabase connection.
- Starts orchestrator background refresh.
- Prewarms datasets and LLM cache (if enabled).

Health endpoints:
- GET /health
- GET /health/db
- GET /health/cache

## Operational Notes

- Redis is optional; if missing the system still runs.
- Prewarm can be disabled in development if startup is slow.
- Short TTL + stale window is recommended for low latency.
- Protect admin endpoints in production with auth and RLS.
