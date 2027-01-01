# 15-05 — Stale backend diagnosis and recovery

## Confirmed cause
The live backend on port 8000 returns 200 for OpenAPI, but its route list lacks `/api/v1/auth/guest`; POST returns 404 with `Not Found`. Its working directory matches this project. Current disk settings are development + SQLite with guest entry enabled. The running process predates the guest endpoint.

## Changes
- Added `--reload --reload-dir app` to the loopback-only backend development command.
- ChatEntry distinguishes a missing route from intentionally disabled guest mode and provides the exact restart/Retry recovery for a missing route.
- Added troubleshooting instructions to LOCAL_SETUP.md.

## Validation
- Chatbot production build and targeted ChatEntry lint passed; diff whitespace check passed.
- Existing uvicorn standard dependency provides the reload watcher.
- No backend behavior or identity restrictions changed; existing guest/auth tests were not rerun for a script/error-copy change.

## Pending runtime action
The sandbox denies binding a local server socket. The existing server was therefore left running rather than stopped without replacement capability. User must press Ctrl+C in the terminal running the app, run `npm run dev`, then choose Try again on the chat page. Live guest repair remains unverified until that restart.
