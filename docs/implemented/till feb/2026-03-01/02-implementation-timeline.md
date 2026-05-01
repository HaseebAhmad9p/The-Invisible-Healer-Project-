# Implementation Timeline (What Has Been Done So Far)

## Pre-Phase Foundations
- Core FastAPI backend created with catalog entities and chat flow base.
- Supabase-backed storage and migration pipeline introduced.
- Case 1 health-issue-first chat model implemented and iterated.

## Milestone/Phase Summary (From `.planning/phases`)

### Phase 04 - Doctor Consultation Catalog + Chat CTA
- Public doctor catalog APIs added.
- Prescription preview extended with deterministic recommended doctor selection.
- Chatbot frontend doctor list/detail pages and consultation CTA card integrated.

### Phase 05 - Consultation Lifecycle + Operations
- Consultation statuses aligned to operations model (`created`, `scheduled`, `cancelled`, `appeared`, `completed`).
- Admin consultation workflows and KPI cards updated.
- Migration `019_update_consultation_status_workflow.sql` added.

### Phase 06 - Chatbot Auth Foundation
- Chatbot auth flow implemented (email/password + Google).
- Protected routes and auth UX introduced.
- Mock auth paths removed in chatbot context.

### Phase 07 - Backend Auth Source Of Truth
- Backend auth tables, auth service, and `/api/v1/auth/*` endpoints implemented.
- Server-side cookie sessions established as auth source of truth.
- Chatbot frontend switched to backend auth API.

### Phase 08 - Authenticated Chat Memory
- Chat sessions linked to authenticated users.
- Owned history list/detail APIs implemented.
- Session ownership checks enforced server-side.

### Phase 09 - Auth Hardening
- 09-01: Email verification, password reset, session management routes.
- 09-02: CSRF enforcement and auth-only chat routes.
- 09-03: Auth anomaly alerting and security alerts endpoint.

### Phase 10 - Chat Baseline Parity
- Session rename/pin/delete.
- Sidebar search/collapse state.
- Retry/regenerate/edit-last/stop/copy controls.

## Current Date Snapshot Status
As of 2026-03-01, the codebase includes all phase outcomes above plus continued domain/runtime improvements in chat recommendation and media/content support.
