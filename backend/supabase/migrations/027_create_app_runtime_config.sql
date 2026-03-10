-- ============================================
-- Migration 027: Runtime Configuration Store
-- Stores dynamic policy flags/limits editable from admin UI.
-- ============================================

CREATE TABLE IF NOT EXISTS public.app_runtime_config (
  key TEXT PRIMARY KEY,
  value_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_app_runtime_config_value_json
  ON public.app_runtime_config USING GIN (value_json);

DO $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM pg_proc WHERE proname = 'update_updated_at_column'
  ) THEN
    IF NOT EXISTS (
      SELECT 1
      FROM pg_trigger
      WHERE tgname = 'update_app_runtime_config_updated_at'
    ) THEN
      CREATE TRIGGER update_app_runtime_config_updated_at
        BEFORE UPDATE ON public.app_runtime_config
        FOR EACH ROW
        EXECUTE FUNCTION update_updated_at_column();
    END IF;
  END IF;
END $$;

INSERT INTO public.app_runtime_config (key, value_json)
VALUES (
  'followup_policy',
  '{
    "max_depth": 18,
    "target_word_limit": 300,
    "hard_word_limit": 350,
    "enable_clarifying_fallback": true,
    "enable_repeat_escalation": true,
    "enable_suggestions": true
  }'::jsonb
)
ON CONFLICT (key) DO NOTHING;

