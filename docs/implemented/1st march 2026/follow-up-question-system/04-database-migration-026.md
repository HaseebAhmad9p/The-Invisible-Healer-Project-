# Migration 026 - Follow-Up Tracking and Limits

## File
`backend/supabase/migrations/026_followup_tracking_and_limits.sql`

## Added Columns
- `followup_turn_count INTEGER DEFAULT 0`
- `followup_question_log JSONB DEFAULT '[]'`
- `followup_repeat_map JSONB DEFAULT '{}'`
- `followup_last_intent TEXT`
- `followup_last_route TEXT`
- `followup_closed BOOLEAN DEFAULT FALSE`

## Indexes
- `idx_chat_sessions_followup_question_log` (GIN)
- `idx_chat_sessions_followup_repeat_map` (GIN)

## Reason
Persistence is required to keep follow-up behavior stable across long sessions and restored sessions.
