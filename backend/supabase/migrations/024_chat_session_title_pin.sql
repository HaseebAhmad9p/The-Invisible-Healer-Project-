-- ============================================
-- Migration 024: Chat session metadata for UX
-- Adds user-custom title and pin state for chat history management.
-- ============================================

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS custom_title TEXT;

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS is_pinned BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_pin_updated
  ON public.chat_sessions(user_id, is_pinned DESC, updated_at DESC);
