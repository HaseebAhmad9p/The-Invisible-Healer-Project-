# Admin Folder

This folder implements the protected admin backend mounted under `/admin`.

## What this folder owns

- admin access control
- admin router composition
- shared CRUD helpers for admin endpoints
- admin-only ID and slug generation helpers
- the resource route package in `routes/`

## Main files

- `router.py`: builds the `/admin` router and applies global admin dependencies
- `auth.py`: authenticates admin requests using either a Supabase bearer token or the legacy session cookie
- `base.py`: shared CRUD helper functions for parsing, metadata handling, and consistent HTTP errors
- `utils.py`: admin enablement checks, allowlist helpers, ID generation, slug generation, and content-preservation helpers
- `routes/`: per-resource admin endpoints

## How this folder works

1. `router.py` blocks the whole admin API when admin is disabled.
2. `auth.py` verifies the caller and checks the allowlisted admin user IDs.
3. A route file parses incoming payloads into admin schemas.
4. Validation and cleanup helpers are applied where needed.
5. The route writes through the Supabase store.
6. The store invalidates orchestrator caches after writes so public reads see fresh data.

## Main responsibilities

- CRUD for clinical content like symptoms, health issues, products, remedies, and red flags
- CRUD for content like blogs, videos, foods, doctors, and consultations
- runtime policy editing
- upload and delete endpoints for media assets

This folder is the administrative write surface for the backend.
