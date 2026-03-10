# Project

The Invisible Healer is a full-stack health guidance platform with:
- `backend` (FastAPI + Supabase)
- `chatbot-frontend` (public user/chat/catalog app)
- `admin-frontend` (content/admin management)

Core behavior already includes health issue triage, recommendation generation, and catalog browsing.

## Security policy (cross-cutting)

- Security threat modeling is mandatory in GSD execution.
- Source guide: `security threat skill.md` (project root).
- Working guardrail file: `.planning/SECURITY.md`.
- Every future plan must include explicit security checks and mitigation notes before completion.

## Current milestone objective

Harden authenticated user experience around backend-owned identity:
- keep email/password and Google sign-in under backend control
- keep server-backed session cookies as source of auth truth
- link user chat sessions to authenticated user IDs for safe persistence
- expose owned chat history/session restore APIs for revisits

## Completed milestone context

- Doctor consultation discovery is complete in catalog + chat CTA.
- Consultation operations KPIs and lifecycle statuses are complete in admin.
- Chatbot frontend no longer relies on mock auth API.
