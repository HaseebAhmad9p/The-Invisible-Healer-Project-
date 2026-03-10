# Master Index - 2026-03-01

## Objective
Create a full, traceable implementation record for everything currently built across backend, chatbot frontend, and admin frontend.

## Scope
- Source of truth code scanned in:
  - `backend/`
  - `chatbot-frontend/`
  - `admin-frontend/`
  - `.planning/`
  - `backend/supabase/migrations/`
- Current implementation state and historical summary from:
  - `.planning/ROADMAP.md`
  - `.planning/STATE.md`
  - `.planning/phases/*/*SUMMARY.md`
  - `git log` and deletion history

## Folder Map
- `backend/01-backend-wiring-and-runtime.md`
  - App wiring, middleware, orchestrator, chat and admin bootstrapping
- `backend/02-public-api-route-catalog.md`
  - Complete public API route list with purpose
- `backend/03-admin-api-route-catalog.md`
  - Complete admin API route list with purpose
- `backend/04-chat-case-flow-and-data-model.md`
  - Case routing, case handlers, session state, recommendation model
- `backend/05-auth-security-controls.md`
  - Auth/session controls, CSRF, cookie model, alerting
- `backend/06-database-migrations-and-schema-evolution.md`
  - Migrations 001-025 and what each added/changed

- `frontend-chatbot/01-route-map.md`
  - All chatbot routes and auth protection boundaries
- `frontend-chatbot/02-api-calls-and-backend-mapping.md`
  - Chatbot API client calls mapped to backend routes
- `frontend-chatbot/03-feature-implementation-status.md`
  - Implemented UX/features and current limitations

- `frontend-admin/01-route-map.md`
  - Admin route map and protected pages
- `frontend-admin/02-api-calls-and-backend-mapping.md`
  - Admin API client calls mapped to backend admin routes
- `frontend-admin/03-feature-implementation-status-and-gaps.md`
  - Implemented admin features and architecture gaps

- `cross-cutting/01-security-guidelines-and-measures.md`
  - Security guardrails + actual implemented controls
- `cross-cutting/02-end-to-end-api-data-flow.md`
  - End-to-end flow across UI -> API -> services -> DB/datasets
- `cross-cutting/03-verification-results-2026-03-01.md`
  - Compile/lint/build output and interpretation
- `08-commit-history-snapshot.md`
  - High-level chronology and deletion/restructure context

## Executive Status
- Coverage level: high for current codebase and active milestones (phases 04-10).
- Biggest strengths: rich domain APIs, chat orchestration, auth/session hardening, migration-backed evolution.
- Biggest risks: secrets hygiene in tracked env files, admin authorization boundary, unfinished/unused paths, and partial architecture drift.
