BEGIN;

CREATE INDEX IF NOT EXISTS idx_categories_parent_category_id
    ON public.categories(parent_category_id);

CREATE INDEX IF NOT EXISTS idx_categories_name_lower
    ON public.categories((lower(name)));

CREATE INDEX IF NOT EXISTS idx_symptoms_category_id
    ON public.symptoms(category_id);

CREATE INDEX IF NOT EXISTS idx_symptoms_name_lower
    ON public.symptoms((lower(name)));

CREATE INDEX IF NOT EXISTS idx_symptoms_synonyms_gin
    ON public.symptoms USING gin (synonyms);

CREATE INDEX IF NOT EXISTS idx_symptoms_patient_phrases_gin
    ON public.symptoms USING gin (patient_phrases);

CREATE INDEX IF NOT EXISTS idx_health_issues_category_id
    ON public.health_issues(category_id);

CREATE INDEX IF NOT EXISTS idx_health_issues_status
    ON public.health_issues(status);

CREATE INDEX IF NOT EXISTS idx_health_issues_name_lower
    ON public.health_issues((lower(name)));

CREATE INDEX IF NOT EXISTS idx_health_issues_aliases_gin
    ON public.health_issues USING gin (aliases);

CREATE INDEX IF NOT EXISTS idx_products_category_id
    ON public.products(category_id);

CREATE INDEX IF NOT EXISTS idx_products_name_lower
    ON public.products((lower(name)));

CREATE INDEX IF NOT EXISTS idx_products_brand_lower
    ON public.products((lower(brand)))
    WHERE brand IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_products_npn_lower
    ON public.products((lower(npn)))
    WHERE npn IS NOT NULL AND btrim(npn) <> '';

CREATE INDEX IF NOT EXISTS idx_remedies_category_id
    ON public.remedies(category_id);

CREATE INDEX IF NOT EXISTS idx_remedies_action_type
    ON public.remedies(action_type);

CREATE INDEX IF NOT EXISTS idx_remedies_name_lower
    ON public.remedies((lower(name)));

CREATE INDEX IF NOT EXISTS idx_red_flags_category_id
    ON public.red_flags(category_id);

CREATE INDEX IF NOT EXISTS idx_red_flags_urgency
    ON public.red_flags(urgency);

CREATE INDEX IF NOT EXISTS idx_disease_symptoms_disease_id
    ON public.disease_symptoms(disease_id);

CREATE INDEX IF NOT EXISTS idx_disease_symptoms_symptom_id
    ON public.disease_symptoms(symptom_id);

CREATE INDEX IF NOT EXISTS idx_disease_symptoms_hallmark
    ON public.disease_symptoms(disease_id, is_hallmark, weight DESC);

CREATE INDEX IF NOT EXISTS idx_food_categories_status_order
    ON public.food_categories(status, display_order, name);

CREATE INDEX IF NOT EXISTS idx_foods_category_id
    ON public.foods(category_id);

CREATE INDEX IF NOT EXISTS idx_foods_status
    ON public.foods(status);

CREATE INDEX IF NOT EXISTS idx_foods_name_lower
    ON public.foods((lower(name)));

CREATE INDEX IF NOT EXISTS idx_foods_tags_gin
    ON public.foods USING gin (tags);

CREATE INDEX IF NOT EXISTS idx_foods_aliases_gin
    ON public.foods USING gin (aliases);

CREATE INDEX IF NOT EXISTS idx_health_issue_foods_health_issue_type_priority
    ON public.health_issue_foods(health_issue_id, relationship_type, priority, food_id);

CREATE INDEX IF NOT EXISTS idx_health_issue_foods_food_id
    ON public.health_issue_foods(food_id);

CREATE INDEX IF NOT EXISTS idx_food_symptoms_symptom_type_priority
    ON public.food_symptoms(symptom_id, relationship_type, priority, food_id);

CREATE INDEX IF NOT EXISTS idx_food_symptoms_food_id
    ON public.food_symptoms(food_id);

CREATE UNIQUE INDEX IF NOT EXISTS uq_blog_posts_slug_lower
    ON public.blog_posts((lower(slug)));

CREATE INDEX IF NOT EXISTS idx_blog_posts_status_visibility
    ON public.blog_posts(status, visibility);

CREATE INDEX IF NOT EXISTS idx_blog_posts_category_id
    ON public.blog_posts(category_id);

CREATE INDEX IF NOT EXISTS idx_blog_posts_tags_gin
    ON public.blog_posts USING gin (tags);

CREATE INDEX IF NOT EXISTS idx_blog_posts_health_issue_ids_gin
    ON public.blog_posts USING gin (health_issue_ids);

CREATE INDEX IF NOT EXISTS idx_blog_posts_symptom_ids_gin
    ON public.blog_posts USING gin (symptom_ids);

CREATE INDEX IF NOT EXISTS idx_blog_posts_food_ids_gin
    ON public.blog_posts USING gin (food_ids);

CREATE INDEX IF NOT EXISTS idx_blog_posts_product_ids_gin
    ON public.blog_posts USING gin (product_ids);

CREATE INDEX IF NOT EXISTS idx_blog_posts_remedy_ids_gin
    ON public.blog_posts USING gin (remedy_ids);

CREATE UNIQUE INDEX IF NOT EXISTS uq_videos_slug_lower
    ON public.videos((lower(slug)));

CREATE INDEX IF NOT EXISTS idx_videos_status
    ON public.videos(status);

CREATE INDEX IF NOT EXISTS idx_videos_category_id
    ON public.videos(category_id);

CREATE INDEX IF NOT EXISTS idx_videos_source_type
    ON public.videos(source_type);

CREATE INDEX IF NOT EXISTS idx_videos_tags_gin
    ON public.videos USING gin (tags);

CREATE INDEX IF NOT EXISTS idx_videos_health_issue_ids_gin
    ON public.videos USING gin (health_issue_ids);

CREATE INDEX IF NOT EXISTS idx_videos_symptom_ids_gin
    ON public.videos USING gin (symptom_ids);

CREATE INDEX IF NOT EXISTS idx_doctors_status
    ON public.doctors(status);

CREATE INDEX IF NOT EXISTS idx_doctors_featured_sort
    ON public.doctors(is_featured DESC, sort_order, full_name);

CREATE INDEX IF NOT EXISTS idx_doctors_specialty_category_ids_gin
    ON public.doctors USING gin (specialty_category_ids);

CREATE INDEX IF NOT EXISTS idx_doctors_health_issue_ids_gin
    ON public.doctors USING gin (health_issue_ids);

CREATE INDEX IF NOT EXISTS idx_consultation_requests_status
    ON public.consultation_requests(status);

CREATE INDEX IF NOT EXISTS idx_consultation_requests_doctor_id
    ON public.consultation_requests(doctor_id);

CREATE INDEX IF NOT EXISTS idx_consultation_requests_health_issue_id
    ON public.consultation_requests(health_issue_id);

CREATE INDEX IF NOT EXISTS idx_consultation_requests_category_id
    ON public.consultation_requests(category_id);

CREATE INDEX IF NOT EXISTS idx_consultation_requests_created_at_desc
    ON public.consultation_requests(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_consultation_requests_preferred_datetime
    ON public.consultation_requests(preferred_datetime);

CREATE INDEX IF NOT EXISTS idx_consultation_requests_symptom_ids_gin
    ON public.consultation_requests USING gin (symptom_ids);

CREATE INDEX IF NOT EXISTS idx_consultation_requests_email_lower
    ON public.consultation_requests((lower(email)))
    WHERE email IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_anonymous_submissions_status_type
    ON public.anonymous_submissions(status, type);

CREATE INDEX IF NOT EXISTS idx_anonymous_submissions_created_at_desc
    ON public.anonymous_submissions(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_anonymous_submissions_health_issue_ids_gin
    ON public.anonymous_submissions USING gin (related_health_issue_ids);

CREATE INDEX IF NOT EXISTS idx_anonymous_submissions_symptom_ids_gin
    ON public.anonymous_submissions USING gin (related_symptom_ids);

CREATE UNIQUE INDEX IF NOT EXISTS uq_app_users_email_lower
    ON public.app_users((lower(email)))
    WHERE email IS NOT NULL AND btrim(email) <> '';

CREATE INDEX IF NOT EXISTS idx_app_users_created_at_desc
    ON public.app_users(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_app_users_last_login_at_desc
    ON public.app_users(last_login_at DESC);

CREATE INDEX IF NOT EXISTS idx_auth_identities_user_id
    ON public.auth_identities(user_id);

CREATE INDEX IF NOT EXISTS idx_auth_identities_provider
    ON public.auth_identities(provider);

CREATE INDEX IF NOT EXISTS idx_auth_sessions_user_id
    ON public.auth_sessions(user_id);

CREATE INDEX IF NOT EXISTS idx_auth_sessions_expires_at
    ON public.auth_sessions(expires_at);

CREATE INDEX IF NOT EXISTS idx_auth_sessions_revoked_at
    ON public.auth_sessions(revoked_at);

CREATE INDEX IF NOT EXISTS idx_auth_sessions_active_user
    ON public.auth_sessions(user_id, expires_at DESC)
    WHERE revoked_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_auth_audit_log_user_id
    ON public.auth_audit_log(user_id);

CREATE INDEX IF NOT EXISTS idx_auth_audit_log_event
    ON public.auth_audit_log(event);

CREATE INDEX IF NOT EXISTS idx_auth_audit_log_created_at_desc
    ON public.auth_audit_log(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_auth_action_tokens_user_action_created_at
    ON public.auth_action_tokens(user_id, action, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_auth_action_tokens_expires_at
    ON public.auth_action_tokens(expires_at);

CREATE INDEX IF NOT EXISTS idx_auth_action_tokens_unused_expires_at
    ON public.auth_action_tokens(expires_at)
    WHERE used_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_id
    ON public.chat_sessions(user_id);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_user_pin_updated
    ON public.chat_sessions(user_id, is_pinned DESC, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_phase
    ON public.chat_sessions(phase);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_case_1_track
    ON public.chat_sessions(case_1_track);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_health_issue_id
    ON public.chat_sessions(health_issue_id);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_symptom_id
    ON public.chat_sessions(symptom_id);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_product_id
    ON public.chat_sessions(product_id);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_remedy_id
    ON public.chat_sessions(remedy_id);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_food_id
    ON public.chat_sessions(food_id);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_updated_at_desc
    ON public.chat_sessions(updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_question_product_decisions_gin
    ON public.chat_sessions USING gin (question_product_decisions);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_foods_to_include_gin
    ON public.chat_sessions USING gin (foods_to_include);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_foods_to_avoid_gin
    ON public.chat_sessions USING gin (foods_to_avoid);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_followup_question_log_gin
    ON public.chat_sessions USING gin (followup_question_log);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_followup_repeat_map_gin
    ON public.chat_sessions USING gin (followup_repeat_map);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_last_intent
    ON public.chat_sessions(last_intent);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_last_intent_evidence_gin
    ON public.chat_sessions USING gin (last_intent_evidence);

CREATE INDEX IF NOT EXISTS idx_chat_messages_session_id_created_at
    ON public.chat_messages(session_id, created_at);

CREATE INDEX IF NOT EXISTS idx_llm_cache_cache_type
    ON public.llm_cache(cache_type);

CREATE INDEX IF NOT EXISTS idx_llm_cache_expires_at
    ON public.llm_cache(expires_at);

CREATE INDEX IF NOT EXISTS idx_llm_cache_active_expires_at
    ON public.llm_cache(expires_at)
    WHERE expires_at IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_app_runtime_config_value_json_gin
    ON public.app_runtime_config USING gin (value_json);

COMMIT;
