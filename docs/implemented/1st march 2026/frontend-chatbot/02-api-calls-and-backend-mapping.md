# Chatbot API Calls And Backend Mapping

## API Client Base
- `chatbot-frontend/src/api/httpClient.ts`
- `credentials: include` enabled for cookie-auth APIs.
- CSRF header automatically attached for non-GET methods when cookie exists.

## Auth API Mapping
Source: `chatbot-frontend/src/features/auth/api/authApi.ts`

- `POST /auth/register` -> backend register
- `POST /auth/login` -> backend login
- `GET /auth/me` -> session user
- `POST /auth/logout` -> session revoke + cookie clear
- `POST /auth/password/forgot` -> reset token issuance path
- `POST /auth/password/reset` -> token-based password reset + auto login
- `POST /auth/email-verification/resend` -> verification token issuance
- `POST /auth/email-verification/verify` -> email verify consume
- `GET /auth/sessions` -> active sessions
- `GET /auth/security-alerts` -> user security alerts
- `DELETE /auth/sessions/{id}` -> revoke selected session
- `POST /auth/sessions/revoke-others` -> revoke all other sessions
- `POST /auth/google/verify` and redirect to `GET /auth/google/start`

## Chat API Mapping
Sources:
- `features/chat/api/chatApi.ts`
- `features/chat/api/prescriptionApi.ts`
- `features/history/api/historyApi.ts`

- `POST /chat/message` -> main conversation runtime
- `GET /chat/prescription/{session_id}` -> structured prescription preview
- `GET /chat/history` -> owned sessions list
- `GET /chat/history/{session_id}` -> full session turns
- `PATCH /chat/history/{session_id}` -> rename/pin update
- `DELETE /chat/history/{session_id}` -> delete session

## Catalog/API Mapping
Sources:
- `features/chat/api/healthIssueApi.ts`
- `features/chat/api/catalogApi.ts`
- `features/chat/api/blogApi.ts`

- `GET /health-issues`
- `GET /health-issues/{id}`
- `GET /symptoms`, `GET /symptoms/{id}`
- `GET /remedies`, `GET /remedies/{id}`
- `GET /products`, `GET /products/{id}`
- `GET /categories`, `GET /categories/{id}`
- `GET /foods`, `GET /foods/{id}`
- `GET /doctors`, `GET /doctors/{id}`
- `GET /blogs`, `GET /blogs/{id_or_slug}`

## Optional/Fallback Mapping
- `POST /settings/preferences` is attempted by `features/settings/api/settingsApi.ts`.
- Backend route does not exist currently; frontend catches failure and falls back to localStorage.
