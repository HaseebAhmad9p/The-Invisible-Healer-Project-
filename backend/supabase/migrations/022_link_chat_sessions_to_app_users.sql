-- ============================================
-- Migration 022: Link chat sessions to authenticated users
-- Adds session ownership for authenticated chat history.
-- ============================================

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS user_id UUID REFERENCES public.app_users(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_id
  ON public.chat_sessions(user_id);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_id_updated_at
  ON public.chat_sessions(user_id, updated_at DESC);
