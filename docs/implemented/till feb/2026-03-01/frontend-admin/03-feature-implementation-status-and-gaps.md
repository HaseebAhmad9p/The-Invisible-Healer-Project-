# Admin Feature Implementation Status And Gaps

## Implemented
1. Broad entity management
- CRUD pages for primary health entities and taxonomy.

2. Content management
- Blog and video metadata/editor lifecycle with publish controls.
- Rich content editor and media upload flows.

3. Professional operations
- Doctors CRUD and state toggles.
- Consultation request lifecycle handling.

4. Link/data relationship management
- Disease-symptom link maintenance.
- Reverse lookup support for symptom-linked products/remedies/red flags.

## Gaps And Risks
1. Auth model inconsistency
- Admin app currently uses Supabase client auth context.
- Backend-source auth model (used by chatbot) is not consistently applied.

2. Backend admin auth hardening missing
- Admin backend route authorization is not role-based today.

3. Placeholder routes still present
- `/users`, `/roles`, `/settings` are placeholders.

4. Legacy client artifact
- `features/auth/api/authApi.ts` uses `/auth/signup`, which does not match backend `/auth/register`.

## Why This Matters
- Admin is a high-impact surface: data correctness and abuse prevention are critical.
- Converging auth/authorization architecture is required before production exposure.
