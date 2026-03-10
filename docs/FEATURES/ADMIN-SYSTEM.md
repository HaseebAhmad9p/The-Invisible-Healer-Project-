# Admin System

## Purpose

The admin system provides CRUD tooling to manage health issues, symptoms, remedies, products, foods, categories, red flags, and other related content. It is the source of truth for all data used by the chatbot.

## What We Implemented

- Admin CRUD endpoints in the backend.
- Admin UI pages and forms for each entity.
- Validation and reference checks for relationships.
- Cache invalidation on data writes.

## How It Works

### Data Flow

```
Admin UI
 -> Admin API
 -> Supabase Store
 -> Supabase tables
 -> Cache invalidation
```

### CRUD Behavior

- List endpoints fetch datasets (now cached via orchestrator).
- Create and update endpoints validate references.
- Delete endpoints remove dependent links.
- Link tables are updated through dedicated endpoints.

### Cache Impact

- Any write invalidates the relevant dataset cache.
- Link writes invalidate link table caches.
- This ensures chatbot and catalog pages reflect changes quickly.

## Why It Exists

- Keeps medical content curated and consistent.
- Enables safe updates without manual DB edits.
- Centralizes data governance and review.

## Known Gap

The admin dashboard metrics still call Supabase directly and do not use the orchestrator. This can be refactored to backend endpoints for full consistency.

## Key Files

- `backend/app/admin/router.py`
- `backend/app/admin/routes/`
- `backend/app/services/storage/supabase_store.py`
- `admin-frontend/src/features/admin/`
