# 09-03 SUMMARY - Auth Security Event Alerting

## Completed

1. Backend security alerting
- Added auth security alert settings in `backend/app/core/config.py`:
  - `AUTH_SECURITY_ALERT_WINDOW_MINUTES`
  - `AUTH_SECURITY_ALERT_LOGIN_FAIL_THRESHOLD`
  - `AUTH_SECURITY_ALERT_DEDUP_MINUTES`
  - `AUTH_SECURITY_ALERT_FETCH_LIMIT`
- Extended `AuthService` audit logging to:
  - capture richer login-failure metadata (`provider`, `ip`, `email_hash`)
  - detect repeated `LOGIN_FAIL` bursts by IP/account in a bounded time window
  - emit deduplicated `SECURITY_ALERT_LOGIN_FAIL_BURST_IP` and `SECURITY_ALERT_LOGIN_FAIL_BURST_ACCOUNT` events
- Added user-scoped alert retrieval method:
  - `list_security_alerts(user_id, limit)`

2. Auth API and schema updates
- Added backend response schemas:
  - `AuthSecurityAlertItem`
  - `AuthSecurityAlertsResponse`
- Added authenticated endpoint:
  - `GET /api/v1/auth/security-alerts`

3. Frontend security UX updates
- Extended auth API client with:
  - `authApi.listSecurityAlerts()`
- Added Settings panel to display recent account security alerts with detection time and IP context when available.

4. Config template updates
- Added new alerting env vars in:
  - `backend/.env.example`
  - `backend/env.example`
  - `backend/env.development`
  - `backend/env.production`

## Verification

- `cd backend && . .venv/bin/activate && python -m compileall app` passed.
- `npm run lint --prefix chatbot-frontend` passed (warnings only).
- `npm run build --prefix chatbot-frontend` passed.

## Notes

- Alerting currently focuses on repeated login-failure bursts (primary auth abuse signal).
- Alerts are persisted in `auth_audit_log`, enabling future admin dashboards or external alert integrations.
