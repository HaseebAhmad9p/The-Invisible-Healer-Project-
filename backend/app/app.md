# App Folder

This is the main FastAPI backend package.

## What this folder owns

- app startup and shutdown
- middleware for CORS, security headers, and CSRF
- public API routers under `/api/v1`
- admin routers under `/admin`
- shared config, schemas, services, and cache orchestration

## Main files and folders

- `main.py`: boots the FastAPI app, mounts routers, checks Supabase on startup, starts the orchestrator, and exposes health endpoints
- `api/`: public client-facing API package
- `admin/`: protected admin API package
- `core/`: config, DB client, rate limiting, and low-level shared helpers
- `schemas/`: request and response models
- `services/`: business logic layer
- `orchestrator/`: dataset and LLM cache layer

## Request flow

1. A request enters `main.py`.
2. CORS and security middleware run first.
3. CSRF checks run for cookie-authenticated write requests.
4. The request is routed to `api/v1` or `admin`.
5. Routers call service or storage code.
6. Reads often go through the orchestrator and Supabase store.
7. Responses are shaped with schema models before leaving the app.

## Startup flow

1. Load settings from `core/config.py`.
2. Verify Supabase connectivity with `core/database.py`.
3. Start the orchestrator and background cache refresh.
4. Schedule LLM cache prewarm if the database is available.

This folder is the top-level composition layer for the whole backend.
