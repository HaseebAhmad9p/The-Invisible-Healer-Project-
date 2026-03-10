# The Invisible Healer - Full System Overview

Date: 2026-01-25
Status: current production-aligned architecture

## 1. Summary (What We Built)

The Invisible Healer is a health assistant with two frontends and a shared backend. The chatbot frontend provides a conversational experience and a structured library of health content. The admin frontend provides CRUD tools for the content team. The backend centralizes all business logic, data validation, and caching. A multi-level cache orchestrator keeps data hot and makes the database the last priority for reads.

Key features implemented:
- Chat flow for Case 1 (user knows the health issue).
- Slash-triggered health issue picker in chat input.
- Library navigation and list/detail pages for health issues, symptoms, remedies, and products.
- Public catalog APIs for the chatbot frontend.
- Cache orchestrator (L1 memory, L2 Redis, L3 database).
- Unified LLM cache under the orchestrator.
- Cache invalidation on all data writes.

## 2. Product and User Cases (Why It Exists)

The system is designed to provide structured, safe health guidance without generating new medical content. It supports two user cases:

Case 1: User knows the health issue
- Example: "I have a cold."
- The system asks symptom questions specific to that issue.
- Recommendations are generated from curated data.

Case 2: User does not know the health issue
- Example: "I have a headache and dizziness."
- The system collects symptoms and suggests possible conditions (not diagnosis).
- This is planned but not yet implemented to the same depth as Case 1.

Core principle:
- The LLM is a translator, not a doctor.
- All medical knowledge comes from the database.
- The LLM only rephrases and formats.

## 3. System at a Glance (How It Is Structured)

High-level architecture:

```
+--------------------+        +----------------------+        +----------------------+
|   Chatbot UI       | <----> |     Backend API      | <----> |     Supabase DB       |
| React + Vite       |        | FastAPI + Services   |        | Postgres + Storage    |
+--------------------+        | + Cache Orchestrator |        +----------------------+
                               +----------+----------+
                                          |
                                          v
                               +----------------------+ 
                               |      Redis (L2)      |
                               +----------------------+ 

+--------------------+        +----------------------+
|   Admin UI         | <----> |     Backend API      |
| React + Vite       |        | Admin CRUD endpoints |
+--------------------+        +----------------------+
```

Key notes:
- Chatbot UI talks only to backend APIs.
- Admin UI uses backend APIs for CRUD, but still uses Supabase directly for dashboard metrics.
- Redis is optional; if missing, L1 and DB are used.

## 4. Frontend Overview (What the User Sees)

### Chatbot UI

The chatbot UI is a session-based layout with a left sidebar and a main content area.

```
+---------------------------------------------------------------+
| Sidebar                  | Main Content                       |
| - Brand + New chat        | - Chat flow or catalog pages       |
| - Detected symptoms       | - Message list and input           |
| - Library navigation      | - List/detail content views        |
| - Chat history            |                                   |
+---------------------------------------------------------------+
```

User-facing features:
- Chat conversation with question cards.
- Slash picker for health issues (Case 1 only).
- Library navigation for health issues, symptoms, remedies, products.
- List and detail pages that provide full profiles.

### Admin UI

The admin UI provides CRUD for all health content and related entities. It supports linking symptoms, products, remedies, foods, and red flags. Data changes are persisted in Supabase and trigger cache invalidation.

## 5. Backend Overview (What Runs the Logic)

The backend is FastAPI-based and organized into routers, services, schemas, storage, and orchestrator modules.

Key layers:
- API Routers: chat, catalog, health issues, admin.
- Services: chat flow, session manager, recommendation engine, LLM service.
- Storage: Supabase store for CRUD and link tables.
- Orchestrator: multi-level caching and LLM cache.

Backend flow example (catalog list):

```
GET /api/v1/symptoms
 -> Catalog router
 -> Orchestrator get_dataset("symptoms")
 -> L1 hit? L2 hit? DB fallback
 -> Response
```

Backend flow example (chat message):

```
POST /api/v1/chat
 -> SessionManager loads session
 -> Case handler computes next step
 -> LLMService rephrases or formats
 -> Orchestrator LLM cache used
 -> Response
```

## 6. Cache Orchestrator (How We Keep DB Last)

The orchestrator is a shared cache layer with three tiers:
- L1: In-memory cache, per process.
- L2: Redis cache, shared across instances.
- L3: Supabase database, source of truth.

Cache hierarchy:

```
Request
  -> L1 (fast, local)
     -> L2 (fast, shared)
        -> L3 (database)
```

Stale-while-revalidate:
- If L1 or L2 has stale data, it is returned immediately.
- A refresh is triggered in the background.

Dataset registry:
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

LLM cache:
- Uses same L1/L2/L3 flow.
- Falls back to LLM call and then static fallback if LLM fails.

## 7. Data Model Summary (What We Store)

Core entities:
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

Link tables:
- disease_symptoms
- food_symptoms
- health_issue_foods

Entity diagram (simplified):

```
health_issues --(disease_symptoms)--> symptoms
health_issues --(health_issue_foods)--> foods
foods         --(food_symptoms)--> symptoms

remedies, products -> linked_symptoms (embedded list)
```

Notes:
- Symptom questions are embedded inside the symptom record.
- There is no separate questions table in the schema.

## 8. Conversation Flow (Case 1)

Flow sequence:

```
User selects health issue
 -> Load related symptoms
 -> Ask symptom presence
 -> Ask follow-up questions
 -> Collect answers
 -> Generate recommendations
```

State progression:

```
initial
 -> matched_issue
 -> asking_symptoms
 -> asking_questions
 -> recommendations
 -> completed
```

The LLM is used only to rephrase and format. All content comes from the database.

## 9. Admin Flow (CRUD and Data Integrity)

Admin requests flow:

```
Admin UI
 -> Admin API
 -> Supabase store
 -> Supabase tables
 -> Cache invalidation
```

Cache invalidation:
- Create, update, delete operations invalidate relevant datasets.
- Link table updates invalidate their datasets.

This keeps cached reads consistent across the chatbot and admin interfaces.

## 10. Observability and Health

Health endpoints:
- GET /health
- GET /health/db
- GET /health/cache

The cache health endpoint returns:
- L1/L2/DB hits and misses.
- Dataset counts and last refresh times.
- Redis health status.
- LLM cache stats.

## 11. Deployment Topology (Where It Runs)

Production topology:

```
Users
 -> CDN
 -> Chatbot UI (static)
 -> Admin UI (static)
 -> Backend API (FastAPI)
 -> Redis (L2)
 -> Supabase (Postgres + Storage)
 -> OpenAI API
```

Local dev:

```
Browser
 -> Vite dev servers
 -> FastAPI dev server
 -> Supabase (remote)
 -> Redis (optional)
```

## 12. Scaling and Performance (Why This Scales)

Scaling strategy:
- Cache hot datasets in memory and Redis.
- Serve stale data with background refresh to reduce latency spikes.
- Use Redis to share cache across backend instances.
- Prewarm caches on startup.
- Keep LLM responses cached to minimize cost and latency.

Expected behavior under load:
- Most reads are L1 or L2 hits.
- DB reads are rare and mostly for refresh.
- LLM calls are minimized by cache hits.

## 13. Failure Modes and Fallbacks

Redis unavailable:
- Orchestrator falls back to L1 + DB.
- System continues to function, with lower cache hit rate.

Database unavailable:
- Cache can serve stale data for a short window.
- New requests may fail if data is not cached.

LLM unavailable:
- Static fallback responses are used.
- System remains safe and predictable.

## 14. Status and Gaps

Current gaps:
- Admin dashboard still uses Supabase directly for metrics.
- Case 2 is not fully implemented.
- Auth and RLS policies should be hardened for production.

Next recommended steps:
- Move admin dashboard metrics to backend endpoints.
- Complete Case 2 design and testing.
- Add production auth and RLS rules.
- Load testing and TTL tuning.
