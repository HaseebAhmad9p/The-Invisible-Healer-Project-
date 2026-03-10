# GSD Plan 01 - Session Tracking

## Objective
Persist follow-up-specific state inside chat sessions so behavior is deterministic across requests and session restore.

## Context
Follow-up behavior currently relies mostly on transient in-memory context; long conversations need explicit counters and logs.

## Tasks
1. Add follow-up session keys in `SessionManager.init_session`.
2. Load/save these keys in DB mapping (`get_session`/`save_session`).
3. Keep bounded history to avoid unbounded JSON growth.

## Success Criteria
- Session includes: turn count, question log, repeat map, last intent, last route, closed flag.
- Values persist across API turns and restore from DB.
- No backward incompatibility with existing sessions.
