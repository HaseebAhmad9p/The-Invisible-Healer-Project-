# Deletions And Restructures (Historical Highlights)

## Recent Deletions Identified In Git History
- `chatbot-frontend/src/features/auth/hooks/useAuth.ts` removed in platform/auth consolidation period.
- `backend/app/services/chat/llm_router.py` removed and replaced by package form under `backend/app/services/chat/llm_router/`.
- Legacy env file path changes occurred during security/restructure work (`backend/.env*` transitions).
- Older docs and legacy doc trees were removed/reorganized over earlier cleanup commits.

## Structural Restructures
- Monorepo split into explicit `chatbot-frontend` and `admin-frontend` app surfaces.
- Backend auth evolved from frontend-managed auth assumptions to server-source-of-truth model for chatbot.
- Chat services reorganized into case handler folders and dispatcher pre-routing.
- Documentation was moved into `docs/implemented` and `docs/planning` separation.

## Why This Matters
- Explains why some files/functions are referenced in comments but moved.
- Helps distinguish active runtime paths from legacy or superseded paths.
