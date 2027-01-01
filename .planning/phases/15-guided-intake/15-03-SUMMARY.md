# 15-03 — Full-screen landing and direct local chat entry

## Changes
- Removed page max-width, boxed margins and decorative side rails at every breakpoint. Hero minimum height uses the viewport minus the header; long/mobile content can still scroll.
- Added development-SQLite-only, rate-limited `POST /api/v1/auth/guest`. A new browser receives a fresh guest user and the existing HttpOnly session/CSRF cookies. Valid account/guest cookies are reused.
- Added ChatEntry to load/reuse identity before mounting chat. Get Started remains a link to `/chat`; it no longer requires a login form locally. Initialization has loading, retry and optional sign-in behavior, with in-flight request deduplication.
- Account users keep their existing history. LoginForm permits guests to switch to an existing account; guest history is not migrated. Admin permissions and ownership checks are unchanged.
- Guest entry rejects production/non-SQLite/disabled modes and nonlocal or malformed origins. No account IDs or passwords are accepted to select guest identity.

## Verification
- Test first: new guest integration check failed with 404 before implementing the endpoint.
- Full backend suite: 23 tests passed.
- Three guest integration tests passed again after adding malformed-origin handling. Covered separate identities, cookie attributes, session reuse, working chat/history, cross-user history denial, CSRF, logout, admin denial, preservation of password accounts, disabled/production/Supabase modes and cross-site/malformed origins.
- Final chatbot production build passed; existing Browserslist/bundle-size warnings remain.
- Changed frontend file lint: zero errors, two existing Fast Refresh export-pattern warnings in routes/AuthContext.
- Actual local settings confirm guest enabled, development environment, SQLite database.
- Diff whitespace check passed. Browser visual/click verification remains unavailable in this session; no pixel-level or live browser verification claimed.

## Runtime action
Restart the existing `npm run dev` process once to load the new backend endpoint. Frontend hot reload alone cannot register that endpoint in the running backend.

## Security and limitations
Reuses existing server-owned authentication, CSRF and chat ownership. No shared demo account, frontend credential or admin access is introduced. Guest history is tied to its browser cookie and becomes inaccessible after logout/expiry/cookie clearing. Guest sessions are for the current local development runtime; production guest access requires separate design work.
