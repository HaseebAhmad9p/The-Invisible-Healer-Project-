BEGIN;

DROP TRIGGER IF EXISTS trg_categories_set_updated_at ON public.categories;
CREATE TRIGGER trg_categories_set_updated_at
    BEFORE UPDATE ON public.categories
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_symptoms_set_updated_at ON public.symptoms;
CREATE TRIGGER trg_symptoms_set_updated_at
    BEFORE UPDATE ON public.symptoms
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_health_issues_set_updated_at ON public.health_issues;
CREATE TRIGGER trg_health_issues_set_updated_at
    BEFORE UPDATE ON public.health_issues
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_products_set_updated_at ON public.products;
CREATE TRIGGER trg_products_set_updated_at
    BEFORE UPDATE ON public.products
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_remedies_set_updated_at ON public.remedies;
CREATE TRIGGER trg_remedies_set_updated_at
    BEFORE UPDATE ON public.remedies
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_red_flags_set_updated_at ON public.red_flags;
CREATE TRIGGER trg_red_flags_set_updated_at
    BEFORE UPDATE ON public.red_flags
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_food_categories_set_updated_at ON public.food_categories;
CREATE TRIGGER trg_food_categories_set_updated_at
    BEFORE UPDATE ON public.food_categories
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_foods_set_updated_at ON public.foods;
CREATE TRIGGER trg_foods_set_updated_at
    BEFORE UPDATE ON public.foods
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_blog_posts_set_updated_at ON public.blog_posts;
CREATE TRIGGER trg_blog_posts_set_updated_at
    BEFORE UPDATE ON public.blog_posts
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_videos_set_updated_at ON public.videos;
CREATE TRIGGER trg_videos_set_updated_at
    BEFORE UPDATE ON public.videos
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_doctors_set_updated_at ON public.doctors;
CREATE TRIGGER trg_doctors_set_updated_at
    BEFORE UPDATE ON public.doctors
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_consultation_requests_set_updated_at ON public.consultation_requests;
CREATE TRIGGER trg_consultation_requests_set_updated_at
    BEFORE UPDATE ON public.consultation_requests
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_consultation_requests_public_request_id ON public.consultation_requests;
CREATE TRIGGER trg_consultation_requests_public_request_id
    BEFORE INSERT ON public.consultation_requests
    FOR EACH ROW
    EXECUTE FUNCTION public.assign_public_request_id();

DROP TRIGGER IF EXISTS trg_anonymous_submissions_set_updated_at ON public.anonymous_submissions;
CREATE TRIGGER trg_anonymous_submissions_set_updated_at
    BEFORE UPDATE ON public.anonymous_submissions
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_app_users_set_updated_at ON public.app_users;
CREATE TRIGGER trg_app_users_set_updated_at
    BEFORE UPDATE ON public.app_users
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_auth_identities_set_updated_at ON public.auth_identities;
CREATE TRIGGER trg_auth_identities_set_updated_at
    BEFORE UPDATE ON public.auth_identities
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_chat_sessions_set_updated_at ON public.chat_sessions;
CREATE TRIGGER trg_chat_sessions_set_updated_at
    BEFORE UPDATE ON public.chat_sessions
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_chat_messages_touch_session ON public.chat_messages;
CREATE TRIGGER trg_chat_messages_touch_session
    AFTER INSERT ON public.chat_messages
    FOR EACH ROW
    EXECUTE FUNCTION public.touch_chat_session_from_message();

DROP TRIGGER IF EXISTS trg_llm_cache_set_updated_at ON public.llm_cache;
CREATE TRIGGER trg_llm_cache_set_updated_at
    BEFORE UPDATE ON public.llm_cache
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

DROP TRIGGER IF EXISTS trg_app_runtime_config_set_updated_at ON public.app_runtime_config;
CREATE TRIGGER trg_app_runtime_config_set_updated_at
    BEFORE UPDATE ON public.app_runtime_config
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

COMMIT;
