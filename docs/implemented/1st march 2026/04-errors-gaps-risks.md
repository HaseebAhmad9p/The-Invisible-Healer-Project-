# Errors, Gaps, And Risks (Audit Findings)

## Critical
1. Secret exposure risk in tracked env files
- Files: `backend/env.development`, `backend/env.production`, `backend/env.example`, `backend/.env.example`
- Risk: real API keys/secrets present in repository-tracked templates.
- Impact: credential leakage and account/service compromise risk.
- Required action: rotate credentials immediately and replace with placeholders.

2. Admin authorization boundary is weak
- Admin routes are behind `is_admin_enabled()` feature toggle, not explicit user role authorization.
- Risk: if admin is enabled in an exposed environment, admin CRUD surface is broadly reachable.
- Required action: enforce authenticated admin role checks server-side on all `/admin/*` routes.

## High
3. Admin frontend auth architecture drift
- Admin UI currently authenticates via client-side Supabase (`admin-frontend/src/features/auth/context/AuthContext.tsx`) instead of backend auth source of truth used by chatbot.
- Risk: split auth model, inconsistent session/control posture.
- Required action: converge admin auth on backend-managed session model or implement explicit, audited admin auth layer.

4. Case 2 flow exists but is not wired by dispatcher
- File exists: `backend/app/services/chat/case_1_handler/symptom_flow.py` (header says case2 path).
- Current `flow_dispatcher.py` routes symptom-first input into Case 1 derived-health-issue path.
- Risk: intended symptom-product standalone flow not reachable.

## Medium
5. Route/model mismatch leftovers
- `admin-frontend/src/features/auth/api/authApi.ts` uses `/auth/signup` while backend route is `/auth/register`.
- This path appears currently unused but is misleading and error-prone.

6. Placeholder/unimplemented surfaces
- `backend/app/admin/routes/lookups.py` defines router without endpoints.
- `chatbot-frontend` settings API posts to optional `/settings/preferences` route that is not implemented server-side (client fallback exists).

7. Migration naming hygiene issues
- Duplicate migration number `015_*` appears twice.
- `018_update_chat_session.sql` comment header still says migration 007.
- Impact: operational confusion during deployment sequencing.

8. Documentation drift
- `backend/README.md` claims `/admin/*` requires admin auth, but current backend route dependency is only enable/disable gating.

## Low
9. Build-size and lint warning debt
- Both frontends build successfully but report chunk-size warnings and multiple lint warnings.
- No immediate runtime blocker, but maintainability/performance debt remains.
