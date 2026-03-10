# Admin Runtime Follow-Up Policy

## Added Runtime Policy Store
Migration:
- `backend/supabase/migrations/027_create_app_runtime_config.sql`

Table:
- `app_runtime_config (key, value_json, created_at, updated_at)`

Seeded key:
- `followup_policy`

## Backend Runtime Service
New service:
- `backend/app/services/runtime_config_service.py`

Capabilities:
- read and cache follow-up policy
- sanitize and bound policy values
- update policy via DB upsert
- fallback to defaults if read fails

## Admin API
New route:
- `GET /admin/runtime-config/followup-policy`
- `PUT /admin/runtime-config/followup-policy`

File:
- `backend/app/admin/routes/runtime_config.py`

## Admin UI
- Replaced `/settings` placeholder with real Follow-Up Policy page.
- Admin can control:
  - max depth
  - target/hard word limits
  - clarifying fallback toggle
  - repeat escalation toggle
  - suggestions toggle

Files:
- `admin-frontend/src/features/admin/pages/SettingsPage.tsx`
- `admin-frontend/src/features/admin/api/adminApi.ts`
- `admin-frontend/src/features/admin/types.ts`
- `admin-frontend/src/app/routes.tsx`
