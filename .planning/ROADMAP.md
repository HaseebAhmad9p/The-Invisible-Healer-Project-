# Roadmap

## Milestone: Guided Condition and Symptom Intake

### Phase 15 - User-directed one-question interview

- [x] 15-01: 10–20 total questions, personal-report routing, persisted answers, current source import, relationship-based options and review gating.
- [x] 15-02: Opsyra-inspired public landing page, Invisible Healer copy, Get Started chat entry and responsive navigation; build/lint/render verified, browser visual review pending.
- [x] 15-03: Full-width/viewport landing and direct local guest chat entry; isolated cookie identities, account reuse, ownership/CSRF/admin checks and integration tests.
- [x] 15-04: Match the live Q&A workspace to the supplied screenshot; compact rail/drawer, minimal messages/composer and real answer chips; build/lint/render/backend checks passed.
- [x] 15-05 code: Diagnose stale backend missing guest endpoint; add development autoreload and actionable recovery. Live verification awaits user's one-time Terminal restart.
- [x] 15-06: Automatic chat following, connected symptom-first interviews and source-grounded LLM question wording; preserved count/validation/ownership, 33 backend tests and frontend checks passed.
- Runtime action: restart the existing dev process to load the new backend. Clinical review is required before enabling personalized medicine/dose rules from draft sources.

## Milestone: Local Data Runtime

### Phase 14 - Supplied documents and local operation

- [x] 14-01: SQLite persistence, local image storage, Word document/entity import, RAG chunking, backend admin dashboard, setup and verification.
- [x] 14-02: Verify offline seed and configured admin access; show dashboard request failures instead of fake zero counts.
- Remaining runtime configuration: local OpenAI API key, optional semantic embeddings, and restart the running dev process to load the administrator allowlist.

## Cross-cutting execution policy

- Every new phase/plan must pass the security gate in `.planning/SECURITY.md`.
- Security checks are required in plan success criteria and summary validation notes.

## Milestone: Doctor Consultation Catalog + Chat CTA

### Phase 04 - Doctor Consultation Catalog + Chat CTA

- [x] 04-01: Backend public doctor catalog endpoints + recommendation doctor selection
- [x] 04-02: Frontend catalog doctors list/detail + sidebar routes
- [x] 04-03: Chat recommendation consultation card + verification

## Milestone: Consultation Operations + Google Meet

### Phase 05 - Consultation Lifecycle Metrics

- [x] 05-01: Consultation workflow status update + admin KPI cards (made/cancelled/appeared/took consultation)

## Milestone: User Authentication (Chatbot)

### Phase 06 - Sign-In Foundation

- [x] 06-01: Supabase auth integration for chatbot (email/password + Google OAuth + persistent auto-login)

### Phase 07 - Backend Auth Source Of Truth

- [x] 07-01: Backend auth tables + session-cookie auth API + chatbot switch to backend auth endpoints

### Phase 08 - Authenticated Chat Memory

- [x] 08-01: Link chat sessions to authenticated users + owned chat history/session restore API

### Phase 09 - Auth Hardening (Next)

- [x] 09-01: Email verification/forgot-password flow and stronger auth UX states
- [x] 09-02: CSRF token flow + strict auth-only chat route enforcement
- [x] 09-03: Security event alerting for auth anomalies

## Milestone: Chat Baseline Parity

### Phase 10 - Baseline UX Feature Completion

- [x] 10-01: Rename/delete sessions, search/pin, copy/retry/regenerate/stop/edit-last, collapsible responsive sidebar

## Milestone: Follow-Up Safety and Quality

### Phase 11 - Follow-Up Question System (First Pass)

- [x] 11-01: Backend follow-up runtime safety wrapper (intent/relevance/clarifying/repeat/length controls)
- [x] 11-02: Session persistence + DB migration for follow-up state
- [x] 11-03: Verification + implementation documentation in dated folder

### Phase 12 - Follow-Up UI + Admin Runtime Controls

- [x] 12-01: Structured follow-up suggestions contract + chatbot clickable suggestion chips
- [x] 12-02: Admin runtime follow-up policy management + DB-backed config store

## Milestone: RAG Basic Q&A + Intent-Gated Guided Care

### Phase 13 - RAG Basic Q&A

- [ ] 13-01: Vector foundation + existing admin chunk index
- [ ] 13-02: RAG Q&A service over indexed chunks
- [ ] 13-03: LLM intent router before guided flow dispatcher
- [ ] 13-04: Chat UI guided-care CTA + scenario verification
