# Public API Route Catalog

All routes below are mounted under `/api/v1` in `backend/app/main.py` unless noted otherwise.

| Method | Path | Source | Why This Exists |
|---|---|---|---|
| `POST` | `/auth/email-verification/resend` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `POST` | `/auth/email-verification/verify` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `GET` | `/auth/google/callback` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `GET` | `/auth/google/start` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `POST` | `/auth/google/verify` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `POST` | `/auth/login` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `POST` | `/auth/logout` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `GET` | `/auth/me` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `POST` | `/auth/password/forgot` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `POST` | `/auth/password/reset` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `POST` | `/auth/register` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `GET` | `/auth/security-alerts` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `GET` | `/auth/sessions` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `POST` | `/auth/sessions/revoke-others` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `DELETE` | `/auth/sessions/{session_id}` | `backend/app/api/v1/auth.py` | Authentication, session lifecycle, account security, and OAuth. |
| `GET` | `/blogs` | `backend/app/api/v1/blogs.py` | Public educational blog listing and detail retrieval. |
| `GET` | `/blogs/{post_identifier}` | `backend/app/api/v1/blogs.py` | Public educational blog listing and detail retrieval. |
| `GET` | `/categories` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/categories/{category_id}` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/chat/history` | `backend/app/api/v1/chat_history.py` | User-owned chat history list/read/update/delete operations. |
| `DELETE` | `/chat/history/{session_id}` | `backend/app/api/v1/chat_history.py` | User-owned chat history list/read/update/delete operations. |
| `GET` | `/chat/history/{session_id}` | `backend/app/api/v1/chat_history.py` | User-owned chat history list/read/update/delete operations. |
| `PATCH` | `/chat/history/{session_id}` | `backend/app/api/v1/chat_history.py` | User-owned chat history list/read/update/delete operations. |
| `POST` | `/chat/message` | `backend/app/api/v1/chat.py` | Primary chat runtime message handling and prescription preview. |
| `GET` | `/chat/prescription/{session_id}` | `backend/app/api/v1/chat.py` | Primary chat runtime message handling and prescription preview. |
| `GET` | `/docs/resolve` | `backend/app/api/v1/docs.py` | Documentation content resolution for linked entity/chunk paths. |
| `GET` | `/docs/{doc_path:path}` | `backend/app/api/v1/docs.py` | Documentation content resolution for linked entity/chunk paths. |
| `GET` | `/doctors` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/doctors/{doctor_id}` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/foods` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/foods/{food_id}` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/health-issues` | `backend/app/api/v1/health_issues.py` | Health issue search/intake and detailed condition content retrieval. |
| `GET` | `/health-issues/{issue_id}` | `backend/app/api/v1/health_issues.py` | Health issue search/intake and detailed condition content retrieval. |
| `GET` | `/products` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/products/{product_id}` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/remedies` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/remedies/{remedy_id}` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/symptoms` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |
| `GET` | `/symptoms/{symptom_id}` | `backend/app/api/v1/catalog.py` | Public library and catalog browsing endpoints. |

## Non-`/api/v1` Health Endpoints

| Method | Path | Source | Why This Exists |
|---|---|---|---|
| `GET` | `/health` | `backend/app/main.py` | Liveness probe for service availability. |
| `GET` | `/health/db` | `backend/app/main.py` | Readiness check for database connectivity. |
| `GET` | `/health/cache` | `backend/app/main.py` | Cache/runtime observability endpoint. |
