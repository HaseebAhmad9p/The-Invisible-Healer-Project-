# GSD Plan 06 - DB Migration and Persistence

## Objective
Create migration for new chat session columns required by follow-up safety logic.

## Tasks
1. Add migration with `followup_*` columns on `chat_sessions`.
2. Add indexes for JSONB tracking fields where useful.
3. Verify migration aligns with service-side read/write fields.

## Success Criteria
- Migration file exists and is idempotent (`IF NOT EXISTS`).
- New columns are sufficient for follow-up policy implementation.
- Session persistence code and schema are aligned.
