# The Invisible Healer - Full System Overview

Date: 2026-01-25
Version: 1.0
Audience: engineering, product, operations
Scope: full system architecture, data model, flows, caching, and deployment

## Table of Contents

1. Purpose and Scope
2. Product Definition and User Cases
3. System at a Glance
4. Frontend Architecture
5. Backend Architecture
6. Cache Orchestrator (L1/L2/L3) and LLM Cache
7. Data Model and Relationships
8. Conversation Flow and State Machine
9. Admin Flow and Data Management
10. Observability and Health Endpoints
11. Security and Privacy Considerations
12. Deployment Topology
13. Scaling and Performance
14. Failure Modes and Fallbacks
15. Configuration Reference
16. File Map (Key Components)
17. Known Gaps and Roadmap

## 1. Purpose and Scope

This document provides a comprehensive, production-grade overview of The Invisible Healer system. It covers the end-to-end architecture across the chatbot frontend, admin frontend, backend services, caching, and the Supabase data layer. It includes ASCII diagrams to visualize system structure, request flows, and data relationships.

This is a living document meant to be shared with leadership, engineers, and operations before scaling to production. It focuses on how the system works today, what guarantees it provides, and where the boundaries and risks are.

## 2. Product Definition and User Cases

The Invisible Healer is a health assistant focused on structured, safe guidance. It has two core user scenarios:

Case 1: User knows the health issue.
- Example: "I have a cold."
- System asks symptom-specific questions.
- System provides recommendations based on known data.

Case 2: User does not know the health issue.
- Example: "I feel dizzy and nauseous."
- System gathers symptoms and suggests possible conditions (not diagnosis).
- This flow is planned but not fully implemented at the same depth as Case 1.

Key product principle:

LLM = translator, not doctor
- All medical knowledge must come from the database.
- The LLM rephrases and formats content only.
- LLM responses are cached and can fall back to static text.

## 3. System at a Glance

High-level component view:

```
                        +------------------------------+
                        |        Chatbot UI            |
                        |  React + Vite + Router       |
                        +--------------+---------------+
                                       |
                                       | HTTPS (REST)
                                       v
                        +------------------------------+
                        |         Backend API          |
                        |  FastAPI + Services + Cache  |
                        +--------------+---------------+
                                       |
                                       | Supabase SDK
                                       v
                        +------------------------------+
                        |        Supabase DB           |
                        |  Postgres + Storage + Auth   |
                        +------------------------------+
                                       ^
                                       |
                +----------------------+
                | Redis (L2 cache)
                |
        +-------+-------+
        | Orchestrator  |
        | L1/L2/L3 cache|
        +---------------+

                        +------------------------------+
                        |         Admin UI             |
                        |  React + Vite + Admin APIs   |
                        +--------------+---------------+
                                       |
                                       | HTTPS (REST or Supabase)
                                       v
                        +------------------------------+
                        |         Backend API          |
                        +------------------------------+
```

Key points:
- The chatbot UI only speaks to backend APIs.
- The backend uses an orchestrator cache for datasets and LLM responses.
- Redis is optional; if unavailable, L1 and DB are used.
- The admin UI uses backend APIs for CRUD but still uses Supabase directly for dashboard metrics.

## 4. Frontend Architecture

### 4.1 Chatbot Frontend

The chatbot frontend is a React + Vite application with a session-centric layout. The left sidebar provides navigation, and the right pane holds the conversation or catalog pages. The design is production-grade, with consistent cards, typography, and states.

Key components:
- `SessionShell`: overall layout with sidebar and content area.
- `ChatSidebar`: left nav, session list, detected symptoms, library links.
- `ChatWindow`: conversation display, questionnaire, message list.
- `InputBar`: chat input, slash picker, action buttons.
- Catalog pages: list and detail pages for Health Issues, Symptoms, Remedies, Products.

Component layout:

```
SessionShell
  +-- ChatSidebar
  |     +-- Brand header
  |     +-- New chat button
  |     +-- Detected symptoms card
  |     +-- Library navigation
  |     +-- Chat history
  |     +-- Footer (user/settings)
  |
  +-- Main Content
        +-- ChatWindow (when in chat)
        |     +-- QuestionnaireCard (optional)
        |     +-- MessageBubble list
        |     +-- InputBar
        |
        +-- CatalogShell (when browsing library)
              +-- List pages (CatalogList)
              +-- Detail pages (DetailSection)
```

### 4.2 Slash Picker in Chat Input

The slash picker is designed to mimic command-based selection patterns. It appears when the user types "/" anywhere in the input and has not added whitespace after it. It is active only for Case 1.

Behavior:
- Shows a floating list of matching health issues.
- Supports keyboard navigation (up/down, Enter).
- Auto-sends the selection as a new message.
- Clears the input and re-focuses the text area.

Slash picker flow:

```
User types: "I have /mig"
           |
           v
InputBar detects "/" and query "mig"
           |
           v
Fetch suggestions -> list shown
           |
           v
User selects "Migraine"
           |
           v
Auto-send message "Migraine"
```

### 4.3 Library Pages

Each category has a list page and a detail page:
- Health Issues: `/health-issues` and `/health-issues/:id`
- Symptoms: `/symptoms` and `/symptoms/:id`
- Remedies: `/remedies` and `/remedies/:id`
- Products: `/products` and `/products/:id`

Each list page:
- Search input (debounced).
- Responsive grid of cards.
- Loading skeletons, error state, empty state.

Each detail page:
- Overview section.
- Key facts.
- Linked entities (symptoms, remedies, products, red flags).
- Additional fields (warnings, dosage, etc.) where applicable.

### 4.4 Admin Frontend

The admin frontend is also React + Vite and uses a dedicated admin API client to call backend endpoints. It provides CRUD pages for all domain entities.

Important note:
- The admin dashboard page currently uses Supabase directly for counts and recent changes.
- This bypasses the orchestrator cache.
- CRUD operations use backend admin endpoints and therefore benefit from cache-backed reads.

## 5. Backend Architecture

The backend is built on FastAPI and organized into routers, services, schemas, and a storage layer. It implements API endpoints for chat, history, catalog, health issues, and admin operations.

Key router modules:
- `backend/app/api/v1/chat.py`
- `backend/app/api/v1/chat_history.py`
- `backend/app/api/v1/health_issues.py`
- `backend/app/api/v1/catalog.py`
- `backend/app/admin/router.py` (admin endpoints)

Core services:
- `backend/app/services/chat/` contains chat flow logic.
- `backend/app/services/llm_service.py` handles LLM rephrasing and caching.
- `backend/app/services/storage/supabase_store.py` handles database access.

Infrastructure:
- `backend/app/orchestrator/` is the cache layer.
- `backend/app/core/database.py` provides Supabase client.
- `backend/app/core/rate_limit.py` provides request throttling.

Request flow for a catalog list:

```
Client -> GET /api/v1/symptoms
            |
            v
Catalog router -> orchestrator.get_dataset("symptoms")
            |
            v
L1 cache? -> L2 cache? -> DB fallback
            |
            v
Response -> client
```

Request flow for a chat message (simplified):

```
Client -> POST /api/v1/chat
            |
            v
SessionManager -> Case handler -> LLMService
            |                 |
            |                 +-- Orchestrator LLM cache
            |
            +-- Orchestrator datasets (symptoms, health issues)
            |
            v
Response -> client
```

## 6. Cache Orchestrator (L1/L2/L3) and LLM Cache

### 6.1 Goals

The orchestrator exists to:
- Keep the database as the last priority for reads.
- Serve most data from L1 or L2 caches.
- Reduce latency under high traffic.
- Provide consistent caching for LLM responses and datasets.

### 6.2 Cache Hierarchy

```
                   +--------------------+
Request -> L1 ---> | In-memory cache    |
                   +--------------------+
                          |
                          | miss/stale
                          v
                   +--------------------+
                   | Redis (L2 cache)   |
                   +--------------------+
                          |
                          | miss/stale
                          v
                   +--------------------+
                   | Database (L3)      |
                   +--------------------+
```

Stale-while-revalidate:
- If L1 or L2 has stale data, return it immediately.
- Trigger background refresh for that dataset.

### 6.3 Orchestrator Components

```
Orchestrator
  +-- InMemoryCache (L1)
  +-- RedisCache (L2)
  +-- SupabaseStore (L3)
  +-- Dataset registry
  +-- Background refresh thread
  +-- Stats tracking
  +-- LLMCache (shared strategy)
```

### 6.4 Cached Datasets

Managed datasets (registry):
- health_issues
- symptoms
- remedies
- products
- categories
- red_flags
- foods
- food_categories
- disease_symptoms (link table)
- food_symptoms (link table)
- health_issue_foods (link table)

Notes:
- There is no separate `questions` table in the current schema.
- Symptom questions are embedded in symptom records.

### 6.5 LLM Cache

LLM cache uses the same L1/L2/L3 strategy:
- L1 memory cache
- Redis cache
- Supabase `llm_cache` table
- OpenAI LLM call
- Static fallback responses

LLM cache flow:

```
LLM request
  -> L1 hit? return
  -> L2 hit? return and populate L1
  -> DB hit? return and populate L1/L2
  -> Call LLM -> store in L1/L2/DB
  -> Fallback (static) if LLM fails
```

LLM cache prewarm:
- Loads most frequently used responses by hit_count.
- Configurable via `LLM_CACHE_PREWARM_LIMIT`.

### 6.6 Cache Invalidation

Cache invalidation is handled in the Supabase store:
- Create, update, delete on an entity invalidates its dataset.
- Link table writes invalidate the corresponding link dataset.
- This keeps caches consistent after admin updates.

## 7. Data Model and Relationships

### 7.1 Core Entities

- health_issues
- symptoms
- remedies
- products
- categories
- red_flags
- foods
- food_categories
- chat_sessions
- chat_messages
- llm_cache

### 7.2 Link Tables

- disease_symptoms (health_issue <-> symptom)
- food_symptoms (food <-> symptom)
- health_issue_foods (health_issue <-> food)

### 7.3 Entity Relationship Diagram (ASCII)

```
              +------------------+
              |   categories     |
              | id, name, tags   |
              +---------+--------+
                        |
                        |
     +------------------+------------------+
     |                                     |
     v                                     v
+------------+                     +---------------+
| health_issues |                   | symptoms      |
| id, name, ... |                   | id, name, ... |
+------+-------+                   +-------+-------+
       |                                   |
       | disease_symptoms                  |
       +---------------+-------------------+
                       |
                       v
              +---------------------+
              | disease_symptoms    |
              | disease_id, symptom |
              +---------------------+

  +-------------+        +--------------+
  | remedies    |        | products     |
  | id, name... |        | id, name...  |
  +------+------+        +------+-------+
         |                      |
         | linked_symptoms      | linked_symptoms
         +----------+-----------+ 
                    |
                    v
            (embedded list in remedies/products)

  +-------------+        +------------------+
  | foods       |        | food_categories  |
  | id, name... |        | id, name...      |
  +------+------+        +------------------+
         |
         | food_symptoms
         v
  +---------------------+
  | food_symptoms        |
  | food_id, symptom_id  |
  +---------------------+

  health_issues <-> health_issue_foods <-> foods
```

### 7.4 Questions

Symptom questions are embedded within the symptom record:
- There is no standalone questions table in the schema.
- Each symptom can carry its own structured question list.
- This is used by the chat flow for follow-up prompts.

## 8. Conversation Flow and State Machine

### 8.1 Case 1: User Knows Health Issue

Flow summary:
1. Match health issue
2. Load related symptoms
3. Ask symptom questions
4. Collect answers
5. Generate recommendations

Flow diagram:

```
User input
   |
   v
Match health issue by name/alias
   |
   v
Load related symptoms (disease_symptoms)
   |
   v
For each symptom:
  - Ask if present
  - Ask follow-up questions (embedded)
  - Store answers
   |
   v
Generate recommendations
   |
   v
Return formatted response
```

### 8.2 State Machine (Simplified)

```
initial
  |
  v
health_issue_matched
  |
  v
asking_symptoms
  |
  v
asking_questions
  |
  v
recommendations
  |
  v
completed
```

### 8.3 LLM Role

The LLM is used only to:
- Rephrase symptom questions.
- Rephrase follow-up questions.
- Format recommendations.

It does not generate new medical content.

## 9. Admin Flow and Data Management

Admin operations:
- List, read, create, update, delete for each entity.
- Link table operations for disease_symptoms and food relationships.
- Upload operations for images (foods, blog covers, videos, doctors).

CRUD flow:

```
Admin UI -> Admin API -> SupabaseStore -> Supabase
                         |
                         +-- Cache invalidation
```

Admin read operations use orchestrator for cached datasets:
- This improves performance for heavy list pages.
- Writes trigger invalidation so cached reads remain current.

Dashboard note:
- Dashboard still uses Supabase directly for counts and recent changes.
- This bypasses the orchestrator and should be refactored if full caching is required.

## 10. Observability and Health Endpoints

Health endpoints:
- `GET /health` returns basic status.
- `GET /health/db` returns database connectivity.
- `GET /health/cache` returns cache stats and Redis health.

Cache stats include:
- L1 hits
- L2 hits
- DB hits
- misses
- stale served count
- LLM cache stats (hits, LLM calls, fallback usage)

## 11. Security and Privacy Considerations

Current baseline:
- Security headers added to all responses.
- CORS restricted by `ALLOWED_ORIGINS`.
- Rate limiting via SlowAPI.

Recommended production hardening:
- Supabase RLS rules should restrict access by user or session.
- API keys and secrets must be stored in environment variables only.
- Admin endpoints should be protected by authentication and authorization.
- Audit logging for sensitive changes.

## 12. Deployment Topology

Typical production topology:

```
Users
  |
  v
CDN (static assets)
  |
  +--> Chatbot UI (static hosting)
  |
  +--> Admin UI (static hosting)
  |
  v
Backend API (FastAPI)
  |
  +--> Redis (L2 cache)
  |
  +--> Supabase (Postgres + Storage)
  |
  +--> OpenAI API
```

Local development topology:

```
Browser -> Vite dev server (chatbot/admin)
       -> FastAPI dev server
       -> Supabase (remote)
       -> Redis (optional local)
```

## 13. Scaling and Performance

Primary scaling strategies:
- Use L1/L2 cache to reduce DB load.
- Horizontal scale backend instances.
- Use Redis as shared cache across instances.
- Prewarm caches on startup.
- Use stale-while-revalidate to avoid latency spikes.

Performance notes:
- Most requests should hit L1 or L2.
- DB should only be used for cache misses or refresh.
- LLM calls should be minimized by caching.

## 14. Failure Modes and Fallbacks

Redis unavailable:
- Orchestrator logs a warning.
- L1 and DB remain active.
- System continues to function.

Database unavailable:
- Cached data may still serve for a short window.
- Background refresh may fail until DB recovers.

LLM unavailable:
- Static fallback responses are used.
- This preserves safe behavior even during outages.

## 15. Configuration Reference

Backend environment variables:
- `SUPABASE_URL`
- `SUPABASE_KEY`
- `OPENAI_API_KEY`
- `LLM_MODEL` (default gpt-4o-mini)
- `LLM_TEMPERATURE`
- `ALLOWED_ORIGINS`

Orchestrator environment variables:
- `REDIS_URL`
- `ORCH_REDIS_PREFIX`
- `ORCH_L1_TTL_SECONDS`
- `ORCH_L1_STALE_SECONDS`
- `ORCH_L1_MAX_ITEMS`
- `ORCH_REFRESH_INTERVAL_SECONDS`
- `ORCH_PREWARM_DATASETS`
- `ORCH_PREWARM_LLM`
- `LLM_CACHE_TTL_SECONDS`
- `LLM_CACHE_STALE_SECONDS`
- `LLM_CACHE_PREWARM_LIMIT`

## 16. File Map (Key Components)

Frontend (chatbot):
- `chatbot-frontend/src/layouts/SessionShell.tsx`
- `chatbot-frontend/src/features/chat/components/ChatSidebar.tsx`
- `chatbot-frontend/src/features/chat/components/ChatWindow.tsx`
- `chatbot-frontend/src/features/chat/components/InputBar.tsx`
- `chatbot-frontend/src/pages/HealthIssues.tsx`
- `chatbot-frontend/src/pages/HealthIssueDetail.tsx`
- `chatbot-frontend/src/pages/Symptoms.tsx`
- `chatbot-frontend/src/pages/SymptomDetail.tsx`
- `chatbot-frontend/src/pages/Remedies.tsx`
- `chatbot-frontend/src/pages/RemedyDetail.tsx`
- `chatbot-frontend/src/pages/Products.tsx`
- `chatbot-frontend/src/pages/ProductDetail.tsx`
- `chatbot-frontend/src/features/catalog/`

Frontend (admin):
- `admin-frontend/src/features/admin/api/adminclient.ts`
- `admin-frontend/src/features/admin/api/adminapi.ts`
- `admin-frontend/src/pages/Dashboard.tsx`

Backend:
- `backend/app/main.py`
- `backend/app/api/v1/chat.py`
- `backend/app/api/v1/health_issues.py`
- `backend/app/api/v1/catalog.py`
- `backend/app/services/chat/`
- `backend/app/services/llm_service.py`
- `backend/app/services/storage/supabase_store.py`
- `backend/app/orchestrator/`

## 17. Known Gaps and Roadmap

Known gaps:
- Admin dashboard still uses Supabase directly for metrics.
- Case 2 flow is not implemented at the same depth as Case 1.
- Full authentication and authorization for admin routes is not implemented.

Roadmap options:
1. Move admin dashboard to backend endpoints for orchestrator-backed metrics.
2. Add auth and RLS policies for user data isolation.
3. Implement full Case 2 flow and validate with medical domain experts.
4. Add load testing and tune cache TTLs based on real usage.
