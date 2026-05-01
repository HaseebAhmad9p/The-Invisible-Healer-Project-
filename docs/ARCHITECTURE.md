# Architecture

## Purpose

This document explains the system architecture, the boundaries between components, and the reasoning behind major design choices. It is organized by layers and includes diagrams for request flow and data access.

## What We Built

- Two frontends: Chatbot UI and Admin UI.
- One backend: FastAPI application with chat, catalog, and admin APIs.
- Cache orchestrator: L1 in-memory cache, L2 Redis cache, L3 database fallback.
- Supabase as the database and file storage provider.
- LLM integration for rephrasing and formatting only.

## How It Works (Layered View)

```
Presentation Layer
  - Chatbot UI (React + Vite)
  - Admin UI (React + Vite)

API Layer
  - FastAPI routers (chat, catalog, admin)
  - Validation via Pydantic schemas

Domain Layer
  - Chat services (case handlers, symptom logic)
  - Recommendation services
  - LLM service (translation and formatting)

Data Access Layer
  - Supabase store (CRUD, link tables)
  - Cache orchestrator (L1/L2/L3)

Infrastructure Layer
  - Redis for shared cache
  - Supabase Postgres for persistence
  - OpenAI API for LLM rephrasing
```

## Why These Boundaries Exist

- Presentation layer is isolated from data access to keep UI simple.
- API layer enforces schema contracts and stable routes.
- Domain layer keeps conversation logic and recommendation rules consistent.
- Data access layer ensures caching and database access are centralized.
- Infrastructure layer provides scalable and replaceable services.

## Request Flow Diagrams

### Chat Message Flow

```
Chatbot UI
  -> POST /api/v1/chat
     -> SessionManager
     -> Case handler
     -> Orchestrator datasets
     -> LLMService
     -> Orchestrator LLM cache
  -> Response
```

### Catalog List Flow

```
Chatbot UI
  -> GET /api/v1/health-issues
     -> Catalog router
     -> Orchestrator get_dataset
     -> L1 or L2 hit
  -> Response
```

### Admin Update Flow

```
Admin UI
  -> PUT /admin/health-issues/{id}
     -> Supabase store update
     -> Cache invalidation
  -> Response
```

## Component Responsibilities

Chatbot UI
- Conversation UI and input behavior.
- Library navigation for health issues, symptoms, remedies, products.
- Uses backend APIs only.

Admin UI
- CRUD operations for all health content.
- Uses backend APIs for data updates.
- Dashboard metrics still use Supabase directly (pending change).

Backend API
- Validates requests and enforces routing.
- Orchestrates chat flow and content retrieval.
- Centralizes caching and LLM usage.

Cache Orchestrator
- Centralized dataset cache and LLM cache.
- Stale-while-revalidate behavior.
- Background refresh and prewarm.

Supabase
- Source of truth for all content.
- Hosts chat sessions and LLM cache table.
- Stores images (foods, blogs, videos, doctors).

## Design Decisions

- Use cached datasets for read-heavy content to protect DB load.
- Keep LLM isolated to rephrasing to avoid hallucination risk.
- Maintain clear separation between admin and public APIs.
- Use link tables for many-to-many relationships.
- Embed symptom questions to keep schema simpler.

## Key Files

- Backend entrypoint: `backend/app/main.py`
- Cache orchestrator: `backend/app/orchestrator/`
- Chat API: `backend/app/api/v1/chat.py`
- Catalog APIs: `backend/app/api/v1/catalog.py`, `backend/app/api/v1/health_issues.py`
- Admin router: `backend/app/admin/router.py`
- Chatbot routes: `chatbot-frontend/src/app/routes.tsx`
