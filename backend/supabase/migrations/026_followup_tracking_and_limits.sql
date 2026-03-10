-- ============================================
-- Migration 026: Follow-up safety tracking
-- Adds session-level controls for:
-- - follow-up depth limit
-- - repeated-question detection
-- - intent/session logging
-- ============================================

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS followup_turn_count INTEGER NOT NULL DEFAULT 0;

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS followup_question_log JSONB NOT NULL DEFAULT '[]'::jsonb;

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS followup_repeat_map JSONB NOT NULL DEFAULT '{}'::jsonb;

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS followup_last_intent TEXT;

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS followup_last_route TEXT;

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS followup_closed BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX IF NOT EXISTS idx_chat_sessions_followup_question_log
  ON public.chat_sessions USING GIN (followup_question_log);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_followup_repeat_map
  ON public.chat_sessions USING GIN (followup_repeat_map);

