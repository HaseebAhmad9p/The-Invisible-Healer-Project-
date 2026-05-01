# Code Changes (File by File)

## `backend/app/services/chat/post_recomendation_service.py`
- Added follow-up guardrail constants from env.
- Added helper functions for:
  - intent classification
  - relevance check
  - vague prompt detection
  - repeated-question normalization/similarity
  - bounded question history logging
  - consultation soft-close message
  - response word trimming
  - dynamic suggested next asks
- Refactored original handler into `_handle_follow_up_question_core`.
- Added public wrapper `handle_follow_up_question` implementing full policy pipeline.

## `backend/app/services/chat/session_manager.py`
- Added new follow-up tracking keys in init session.
- Added DB create/load/save mapping for follow-up fields.
- Ensured defaults for legacy sessions.

## `backend/supabase/migrations/026_followup_tracking_and_limits.sql`
- Added `followup_*` columns and GIN indexes for JSONB tracking fields.
