# Project

The Invisible Healer is a full-stack health guidance platform with:
- `backend` (FastAPI + local SQLite by default; optional Supabase)
- `chatbot-frontend` (public user/chat/catalog app)
- `admin-frontend` (content/admin management)

Core behavior already includes health issue triage, recommendation generation, and catalog browsing.

## Security policy (cross-cutting)

- Security threat modeling is mandatory in GSD execution.
- Source guide: `security threat skill.md` (project root).
- Working guardrail file: `.planning/SECURITY.md`.
- Every future plan must include explicit security checks and mitigation notes before completion.

## Current milestone objective

Apply the user's latest guided interview behavior:
- A reported disease or symptom starts 10–20 total questions, one at a time.
- Use supplied source documents and both directions of the health-issue/symptom graph.
- Persist answers locally; select documented options only after completion.
- Distinguish source references from validated prescribing rules; no invented dose escalation from symptom counts.
- Keep backend-owned identity, session cookies, chat ownership and admin allowlists.
- OpenAI is optional for general AI answers, not required for deterministic intake collection.

## Completed milestone context

- Doctor consultation discovery is complete in catalog + chat CTA.
- Consultation operations KPIs and lifecycle statuses are complete in admin.
- Chatbot frontend no longer relies on mock auth API.
