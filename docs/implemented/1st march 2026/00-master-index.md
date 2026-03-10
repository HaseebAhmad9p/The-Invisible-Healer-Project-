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
- `09-followup-first-pass-overview.md`
  - First-pass backend implementation scope for Follow-Up Question System
- `10-followup-second-pass-ui-admin-overview.md`
  - Second-pass delivery for chat UI dynamic bubbles and admin runtime config

- `follow-up-question-system/01-requirements-and-decisions.md`
  - Locked requirements/decisions for this pass
- `follow-up-question-system/02-architecture-changes.md`
  - Runtime wrapper architecture and session model additions
- `follow-up-question-system/03-code-changes-file-by-file.md`
  - Exact files and change intent
- `follow-up-question-system/04-database-migration-026.md`
  - New migration details for follow-up tracking columns
- `follow-up-question-system/05-api-route-impact-and-dataflow.md`
  - API impact and internal dataflow changes
- `follow-up-question-system/06-verification-evidence.md`
  - Compile and targeted runtime verification evidence
- `follow-up-question-system/07-risks-gaps-next-pass.md`
  - Known gaps and next implementation pass
- `follow-up-question-system/08-domain-tree.md`
  - Follow-up domain tree (implemented + planned)
- `follow-up-question-system/09-chat-ui-dynamic-bubbles.md`
  - Structured suggestion contract and chat UI chip rendering
- `follow-up-question-system/10-admin-runtime-policy-config.md`
  - Admin-editable runtime follow-up policy and backend config service
- `follow-up-question-system/11-backend-response-contract.md`
  - Response model changes for follow-up suggestions
- `follow-up-question-system/12-verification-ui-admin-builds.md`
  - Build/compile verification for second pass
- `follow-up-question-system/13-live-api-one-by-one-verification.md`
  - Live one-by-one API transcript verification (7 yes + remaining no + 30 follow-ups)
- `follow-up-question-system/14-v3-qa-baseline-and-remediation-plan.md`
  - Full question-answer audit, verdicts, and remediation actions before next fix pass
- `follow-up-question-system/15-v4-post-fix-accuracy-audit.md`
  - Post-fix one-by-one accuracy report with v3 -> v4 comparison and remaining gaps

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
- Coverage level: high for current codebase and active milestones (phases 04-11).
- Biggest strengths: rich domain APIs, chat orchestration, auth/session hardening, follow-up safety guardrails, migration-backed evolution.
- Biggest risks: secrets hygiene in tracked env files, admin authorization boundary, unfinished/unused paths, and partial architecture drift.
