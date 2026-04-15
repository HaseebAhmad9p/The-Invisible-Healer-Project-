BEGIN;

ALTER TABLE public.categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.symptoms ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.health_issues ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.products ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.remedies ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.red_flags ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.disease_symptoms ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.food_categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.foods ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.health_issue_foods ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.food_symptoms ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.blog_posts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.videos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.doctors ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.consultation_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.anonymous_submissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.app_users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.auth_identities ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.auth_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.auth_audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.auth_action_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.llm_cache ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.app_runtime_config ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS categories_public_read ON public.categories;
CREATE POLICY categories_public_read
    ON public.categories
    FOR SELECT
    USING (status = 'active');

DROP POLICY IF EXISTS symptoms_public_read ON public.symptoms;
CREATE POLICY symptoms_public_read
    ON public.symptoms
    FOR SELECT
    USING (true);

DROP POLICY IF EXISTS health_issues_public_read ON public.health_issues;
CREATE POLICY health_issues_public_read
    ON public.health_issues
    FOR SELECT
    USING (status = 'published');

DROP POLICY IF EXISTS products_public_read ON public.products;
CREATE POLICY products_public_read
    ON public.products
    FOR SELECT
    USING (true);

DROP POLICY IF EXISTS remedies_public_read ON public.remedies;
CREATE POLICY remedies_public_read
    ON public.remedies
    FOR SELECT
    USING (true);

DROP POLICY IF EXISTS red_flags_public_read ON public.red_flags;
CREATE POLICY red_flags_public_read
    ON public.red_flags
    FOR SELECT
    USING (true);

DROP POLICY IF EXISTS disease_symptoms_public_read ON public.disease_symptoms;
CREATE POLICY disease_symptoms_public_read
    ON public.disease_symptoms
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1
            FROM public.health_issues hi
            WHERE hi.id = disease_id
              AND hi.status = 'published'
        )
    );

DROP POLICY IF EXISTS food_categories_public_read ON public.food_categories;
CREATE POLICY food_categories_public_read
    ON public.food_categories
    FOR SELECT
    USING (status = 'active');

DROP POLICY IF EXISTS foods_public_read ON public.foods;
CREATE POLICY foods_public_read
    ON public.foods
    FOR SELECT
    USING (status = 'published');

DROP POLICY IF EXISTS health_issue_foods_public_read ON public.health_issue_foods;
CREATE POLICY health_issue_foods_public_read
    ON public.health_issue_foods
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1
            FROM public.health_issues hi
            WHERE hi.id = health_issue_id
              AND hi.status = 'published'
        )
        AND EXISTS (
            SELECT 1
            FROM public.foods f
            WHERE f.id = food_id
              AND f.status = 'published'
        )
    );

DROP POLICY IF EXISTS food_symptoms_public_read ON public.food_symptoms;
CREATE POLICY food_symptoms_public_read
    ON public.food_symptoms
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1
            FROM public.foods f
            WHERE f.id = food_id
              AND f.status = 'published'
        )
    );

DROP POLICY IF EXISTS blog_posts_public_read ON public.blog_posts;
CREATE POLICY blog_posts_public_read
    ON public.blog_posts
    FOR SELECT
    USING (status = 'published' AND visibility = 'public');

DROP POLICY IF EXISTS videos_public_read ON public.videos;
CREATE POLICY videos_public_read
    ON public.videos
    FOR SELECT
    USING (status = 'published');

DROP POLICY IF EXISTS doctors_public_read ON public.doctors;
CREATE POLICY doctors_public_read
    ON public.doctors
    FOR SELECT
    USING (status = 'active');

DROP POLICY IF EXISTS consultation_requests_public_insert ON public.consultation_requests;
CREATE POLICY consultation_requests_public_insert
    ON public.consultation_requests
    FOR INSERT
    WITH CHECK (true);

DROP POLICY IF EXISTS anonymous_submissions_public_insert ON public.anonymous_submissions;
CREATE POLICY anonymous_submissions_public_insert
    ON public.anonymous_submissions
    FOR INSERT
    WITH CHECK (true);

DROP POLICY IF EXISTS consultation_requests_service_role_all ON public.consultation_requests;
CREATE POLICY consultation_requests_service_role_all
    ON public.consultation_requests
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

DROP POLICY IF EXISTS anonymous_submissions_service_role_all ON public.anonymous_submissions;
CREATE POLICY anonymous_submissions_service_role_all
    ON public.anonymous_submissions
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

DROP POLICY IF EXISTS app_users_service_role_all ON public.app_users;
CREATE POLICY app_users_service_role_all
    ON public.app_users
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

DROP POLICY IF EXISTS auth_identities_service_role_all ON public.auth_identities;
CREATE POLICY auth_identities_service_role_all
    ON public.auth_identities
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

DROP POLICY IF EXISTS auth_sessions_service_role_all ON public.auth_sessions;
CREATE POLICY auth_sessions_service_role_all
    ON public.auth_sessions
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

DROP POLICY IF EXISTS auth_audit_log_service_role_all ON public.auth_audit_log;
CREATE POLICY auth_audit_log_service_role_all
    ON public.auth_audit_log
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

DROP POLICY IF EXISTS auth_action_tokens_service_role_all ON public.auth_action_tokens;
CREATE POLICY auth_action_tokens_service_role_all
    ON public.auth_action_tokens
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

DROP POLICY IF EXISTS chat_sessions_service_role_all ON public.chat_sessions;
CREATE POLICY chat_sessions_service_role_all
    ON public.chat_sessions
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

DROP POLICY IF EXISTS chat_messages_service_role_all ON public.chat_messages;
CREATE POLICY chat_messages_service_role_all
    ON public.chat_messages
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

DROP POLICY IF EXISTS llm_cache_service_role_all ON public.llm_cache;
CREATE POLICY llm_cache_service_role_all
    ON public.llm_cache
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

DROP POLICY IF EXISTS app_runtime_config_service_role_all ON public.app_runtime_config;
CREATE POLICY app_runtime_config_service_role_all
    ON public.app_runtime_config
    FOR ALL
    USING (auth.role() = 'service_role')
    WITH CHECK (auth.role() = 'service_role');

COMMIT;
