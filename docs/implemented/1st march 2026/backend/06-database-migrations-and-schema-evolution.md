# Database Migrations And Schema Evolution

## Migration Sequence Overview
- `001`-`005`: core tables, indexes, triggers, RLS, grants.
- `006`-`010`: foods, content/media entities, rich content columns.
- `011`-`017`: seeded medical data and expanded documentation/question schema fields.
- `018`-`027`: session model expansion, consultation workflow, auth system, chat ownership, auth tokens, chat metadata, derived-health-issue flags, follow-up safety tracking, runtime config store.

## Key Evolution Points

### Core Domain Foundation (001-005)
- Introduced major medical entities and relations.
- Added RLS and role grants.

### Food/Content/Doctor/Consultation Expansion (006-010)
- Added food taxonomy and health-issue food relations.
- Added videos, doctors, consultation_requests, blog_posts.
- Added rich content fields for primary entities.

### Recommendation Intelligence Fields (011-017)
- Seeded deeper follow-up docs.
- Added disease-symptom doc fields and question JSON.
- Added baseline docs and why-do-i-have fields.

### Auth + Session Hardening (018-027)
- Persisted question decisions and foods in chat sessions.
- Consultation status workflow normalized.
- Added full app auth tables and grants refresh.
- Linked chat sessions to authenticated app users.
- Added one-time action tokens.
- Added chat custom title/pin.
- Added derived-from-symptom flags in chat sessions.
- Added follow-up safety tracking fields (depth counter, repeat map, intent/route log, closure flag).
- Added DB-backed runtime configuration table for follow-up policy controls.

## Operational Notes
- Duplicate migration number exists for `015_*` files.
- Header comment mismatch exists in migration `018` (label text).
- Deployment teams should use explicit ordered migration manifests rather than filename sort only.
