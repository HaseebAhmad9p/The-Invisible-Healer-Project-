BEGIN;

GRANT USAGE ON SCHEMA public TO anon;
GRANT USAGE ON SCHEMA public TO authenticated;
GRANT USAGE ON SCHEMA public TO service_role;

GRANT SELECT ON public.categories TO anon, authenticated;
GRANT SELECT ON public.symptoms TO anon, authenticated;
GRANT SELECT ON public.health_issues TO anon, authenticated;
GRANT SELECT ON public.products TO anon, authenticated;
GRANT SELECT ON public.remedies TO anon, authenticated;
GRANT SELECT ON public.red_flags TO anon, authenticated;
GRANT SELECT ON public.disease_symptoms TO anon, authenticated;
GRANT SELECT ON public.food_categories TO anon, authenticated;
GRANT SELECT ON public.foods TO anon, authenticated;
GRANT SELECT ON public.health_issue_foods TO anon, authenticated;
GRANT SELECT ON public.food_symptoms TO anon, authenticated;
GRANT SELECT ON public.blog_posts TO anon, authenticated;
GRANT SELECT ON public.videos TO anon, authenticated;
GRANT SELECT ON public.doctors TO anon, authenticated;

GRANT INSERT ON public.consultation_requests TO anon, authenticated;
GRANT INSERT ON public.anonymous_submissions TO anon, authenticated;

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO service_role;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT ALL PRIVILEGES ON TABLES TO service_role;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT ALL PRIVILEGES ON SEQUENCES TO service_role;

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
ON CONFLICT (key) DO UPDATE SET
    value_json = EXCLUDED.value_json,
    updated_at = NOW();

COMMIT;
