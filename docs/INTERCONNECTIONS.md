# Interconnections and Process Integration

## Purpose

This document explains how each major process in the system connects to the others. It is focused on system-level interactions rather than the internal details of each component. It is the "how everything fits together" guide.

## High-Level Interconnection Map

```
Chatbot UI
  -> Backend API
     -> Chat Services
        -> Orchestrator (datasets)
        -> LLMService
           -> Orchestrator (LLM cache)
           -> OpenAI API
     -> Supabase Store (writes)
        -> Supabase DB
        -> Cache invalidation

Admin UI
  -> Backend Admin API
     -> Supabase Store (reads via orchestrator)
     -> Supabase Store (writes)
        -> Cache invalidation
  -> Supabase (dashboard metrics) [direct]

Orchestrator
  -> L1 cache
  -> L2 cache (Redis)
  -> L3 fallback (Supabase DB)
```

## Interconnection by Process

### 1. Chat Input to Data Retrieval

Flow:

```
User input
 -> Chat API
 -> SessionManager
 -> Case handler
 -> Orchestrator datasets (health_issues, symptoms, link tables)
 -> LLMService rephrases questions
 -> Response
```

Why it matters:
- Chat flow depends on fast retrieval of symptoms and health issue data.
- Orchestrator ensures the DB is last priority.
- LLM responses are cached to reduce latency and cost.

### 2. Slash Picker to Health Issue Data

Flow:

```
User types "/" in chat input
 -> Health issue suggestion API
 -> Orchestrator dataset read
 -> Suggestions returned
 -> Selection auto-sends message
```

Why it matters:
- This is a discovery shortcut into Case 1.
- Suggestion speed is critical for user experience.
- L1/L2 cache makes suggestions feel instant.

### 3. Library Pages to Catalog APIs

Flow:

```
User opens library page
 -> Catalog API (list or detail)
 -> Orchestrator dataset read
 -> Response with resolved names and links
```

Why it matters:
- The catalog pages depend on stable, consistent data.
- The orchestrator makes browsing scale under heavy traffic.

### 4. Admin Writes to Cache Consistency

Flow:

```
Admin updates data
 -> Admin API
 -> Supabase Store update
 -> Cache invalidation
 -> Updated data visible in chatbot
```

Why it matters:
- Admin changes must propagate quickly to chatbot views.
- Cache invalidation ensures freshness.

### 5. LLM Caching and Responses

Flow:

```
Chat flow asks for rephrase
 -> Orchestrator LLM cache (L1/L2/L3)
 -> If miss, call OpenAI
 -> Store in caches + DB
 -> Return response
```

Why it matters:
- Prevents repeated LLM calls.
- Keeps response latency consistent.

### 6. Health and Observability

Flow:

```
Ops calls /health/cache
 -> Orchestrator stats
 -> Redis health
 -> LLM cache stats
```

Why it matters:
- Provides live signal for cache performance.
- Enables proactive tuning of TTLs and prewarm limits.

## Process Coupling Summary

Loose coupling:
- Frontends do not access DB directly (except admin dashboard metrics).
- Backend provides a stable API boundary and handles caching internally.

Tight coupling:
- Chat flow depends on symptom data structure.
- LLM cache depends on the `llm_cache` table.
- Admin writes must trigger invalidation to preserve data consistency.

## Critical Dependency Graph

```
Chatbot UI
 -> Backend API
    -> Orchestrator
       -> Redis (optional)
       -> Supabase DB (required)
    -> LLMService
       -> OpenAI API (required for dynamic rephrasing)

Admin UI
 -> Backend API
    -> Supabase DB (required)
```

## Known Disconnects

- Admin dashboard metrics bypass orchestrator.
- Case 2 flow is partially implemented and not fully connected to catalog data.

## Recommended Next Interconnections

- Move admin dashboard metrics to backend endpoints so they use cache.
- Add a single audit stream for admin writes and cache invalidations.
- Connect LLM cache metrics to an external monitoring system.
