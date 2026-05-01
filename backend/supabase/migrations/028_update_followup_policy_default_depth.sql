-- ============================================
-- Migration 028: Follow-up Policy Depth Update
-- Increase default follow-up depth for long QA/hybrid sessions.
-- ============================================

INSERT INTO public.app_runtime_config (key, value_json)
VALUES (
  'followup_policy',
  '{
    "max_depth": 40,
    "target_word_limit": 300,
    "hard_word_limit": 350,
    "enable_clarifying_fallback": true,
    "enable_repeat_escalation": true,
    "enable_suggestions": true
  }'::jsonb
)
ON CONFLICT (key)
DO UPDATE SET
  value_json = jsonb_set(
    COALESCE(public.app_runtime_config.value_json, '{}'::jsonb),
    '{max_depth}',
    '40'::jsonb,
    true
  ),
  updated_at = NOW();
