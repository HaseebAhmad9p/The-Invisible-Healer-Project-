-- ============================================
-- Migration 007: Add foods + question decisions to chat_sessions
-- ============================================

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS question_product_decisions JSONB NOT NULL DEFAULT '[]'::jsonb;

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS foods_to_include JSONB NOT NULL DEFAULT '[]'::jsonb;

ALTER TABLE public.chat_sessions
  ADD COLUMN IF NOT EXISTS foods_to_avoid JSONB NOT NULL DEFAULT '[]'::jsonb;

-- Optional but recommended (for querying/filtering later)
CREATE INDEX IF NOT EXISTS idx_chat_sessions_question_product_decisions
  ON public.chat_sessions USING GIN (question_product_decisions);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_foods_to_include
  ON public.chat_sessions USING GIN (foods_to_include);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_foods_to_avoid
  ON public.chat_sessions USING GIN (foods_to_avoid);

-- Optional: keep updated_at correct if you already use update_updated_at_column()
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM pg_trigger
    WHERE tgname = 'update_chat_sessions_updated_at'
  ) THEN
    CREATE TRIGGER update_chat_sessions_updated_at
      BEFORE UPDATE ON public.chat_sessions
      FOR EACH ROW
      EXECUTE FUNCTION update_updated_at_column();
  END IF;
END $$;
