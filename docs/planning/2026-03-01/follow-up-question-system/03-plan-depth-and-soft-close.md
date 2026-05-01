# GSD Plan 03 - Depth Limit and Soft Close

## Objective
Prevent infinite follow-up loops while preserving useful long Q&A sessions.

## Tasks
1. Add configurable max depth (default in 15-20 range).
2. Stop new deep follow-up once threshold reached.
3. Return consultation-oriented soft-close message and summary link.

## Success Criteria
- Depth limit is enforced in the follow-up entrypoint.
- Session marks closed state after threshold.
- User receives guidance to consult doctor instead of infinite loop.
