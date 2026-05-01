# Core Folder

This folder contains shared infrastructure and low-level configuration helpers.

## Main files

- `config.py`: loads app settings from environment variables
- `database.py`: builds and caches the Supabase client
- `rate_limit.py`: initializes the SlowAPI rate limiter
- `llm_rules.py`: older context-restricted LLM helper

## What this folder owns

- environment-backed settings
- Supabase client creation
- global rate limiting setup
- small cross-cutting helpers used by routers and services

## How this folder works

1. `config.py` reads `.env` values into a cached `Settings` object.
2. `database.py` uses those settings to build the shared Supabase client.
3. `main.py` and other modules depend on these helpers instead of reading env directly.
4. `rate_limit.py` plugs into the FastAPI app during startup.

## Important note

`llm_rules.py` looks like an older standalone LLM utility. The current main LLM flow is centered in `services/llm_service.py` plus the orchestrator LLM cache, not here.

This folder is the infrastructure backbone for the backend package.
