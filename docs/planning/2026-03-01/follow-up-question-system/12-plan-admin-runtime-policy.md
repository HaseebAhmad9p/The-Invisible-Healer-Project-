# GSD Plan 12 - Admin Runtime Follow-Up Policy

## Objective
Allow admin to edit follow-up policy without backend redeploy.

## Tasks
1. Add runtime config storage table via migration.
2. Add backend service + admin routes for follow-up policy get/update.
3. Replace admin settings placeholder with operational Follow-Up Policy page.

## Success Criteria
- Policy can be read/updated from admin UI.
- Follow-up runtime uses dynamic policy values with safe defaults.
- DB-backed config remains bounded and validated.
