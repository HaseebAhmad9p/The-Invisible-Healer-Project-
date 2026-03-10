# End-To-End API Data Flow

## Flow A - Chat Message
1. Chatbot UI calls `POST /api/v1/chat/message`.
2. Backend auth dependency validates session user from cookie.
3. CSRF dependency validates write request token.
4. Session manager loads/claims/validates session ownership.
5. Dispatcher selects flow:
- health issue direct match or
- symptom-derived health issue path
6. Case 1 handler asks symptom/questions and stores answers.
7. Recommendation service composes output context from linked datasets.
8. Session/messages persisted to Supabase tables.
9. UI fetches `GET /api/v1/chat/prescription/{session_id}` for structured preview.

## Flow B - Chat History
1. Chatbot UI calls `GET /api/v1/chat/history`.
2. Backend filters `chat_sessions` by current user id.
3. Backend returns normalized list entries (title, pin, preview).
4. Rename/pin uses `PATCH /api/v1/chat/history/{session_id}` with CSRF.
5. Delete uses `DELETE /api/v1/chat/history/{session_id}` with CSRF.

## Flow C - Public Catalog Browsing
1. Chatbot pages call catalog routes (`/symptoms`, `/products`, `/doctors`, etc.).
2. Backend uses orchestrator datasets and relation mapping.
3. Response includes enriched relation fields (category names, linked symptoms/issues, etc.).

## Flow D - Admin Content CRUD
1. Admin UI `adminApi` client calls `/admin/*` routes.
2. Route validates payload and references.
3. `SupabaseStore` writes entities/links.
4. Orchestrator dataset cache invalidates on affected entity type.
5. Updated data is visible to public/chat surfaces after reload/refresh.

## Flow E - Auth Lifecycle
1. User login/register hits `/api/v1/auth/*`.
2. Auth service validates/creates identity and session.
3. Session cookie + CSRF cookie issued.
4. Subsequent write requests include CSRF header from frontend client.
5. Session revocation endpoints invalidate stored sessions.
6. Security alerts endpoint surfaces suspicious login-failure bursts.

## Cross-System Data Dependencies
- Single backend serves both frontends.
- Supabase is canonical persistence layer.
- Orchestrator caches power read-heavy endpoints.
- Chat recommendation behavior depends on relation integrity in admin-managed data.
