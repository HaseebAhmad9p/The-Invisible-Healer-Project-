BEGIN;

CREATE TABLE IF NOT EXISTS public.app_users (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email text,
    email_verified boolean NOT NULL DEFAULT FALSE,
    name text,
    avatar_url text,
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW(),
    last_login_at timestamptz
);

CREATE TABLE IF NOT EXISTS public.auth_identities (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.app_users(id) ON DELETE CASCADE,
    provider text NOT NULL
        CHECK (provider IN ('password', 'google')),
    provider_user_id text NOT NULL,
    password_hash text,
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW(),
    CONSTRAINT auth_identities_provider_user_unique UNIQUE (provider, provider_user_id),
    CONSTRAINT auth_identities_provider_account_unique UNIQUE (provider, user_id),
    CONSTRAINT auth_identities_password_hash_check CHECK (
        provider <> 'password' OR password_hash IS NOT NULL
    )
);

CREATE TABLE IF NOT EXISTS public.auth_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    session_token_hash text NOT NULL UNIQUE,
    user_id uuid NOT NULL REFERENCES public.app_users(id) ON DELETE CASCADE,
    created_at timestamptz NOT NULL DEFAULT NOW(),
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    ip text,
    user_agent text,
    CONSTRAINT auth_sessions_expiry_check CHECK (expires_at > created_at)
);

CREATE TABLE IF NOT EXISTS public.auth_audit_log (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid REFERENCES public.app_users(id) ON DELETE SET NULL,
    event text NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(metadata) = 'object'),
    created_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.auth_action_tokens (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.app_users(id) ON DELETE CASCADE,
    action text NOT NULL
        CHECK (action IN ('email_verify', 'password_reset')),
    token_hash text NOT NULL UNIQUE,
    expires_at timestamptz NOT NULL,
    used_at timestamptz,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(metadata) = 'object'),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    CONSTRAINT auth_action_tokens_expiry_check CHECK (expires_at > created_at)
);

CREATE TABLE IF NOT EXISTS public.chat_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id text NOT NULL UNIQUE
        CHECK (btrim(session_id) <> ''),
    case_type integer
        CHECK (case_type IS NULL OR case_type = 1),
    case_1_track text
        CHECK (
            case_1_track IS NULL
            OR case_1_track IN ('health_issue', 'derived_health_issue', 'symptom')
        ),
    phase text NOT NULL DEFAULT 'initial'
        CHECK (btrim(phase) <> ''),
    health_issue_id text REFERENCES public.health_issues(id) ON DELETE SET NULL,
    disease_id text REFERENCES public.health_issues(id) ON DELETE SET NULL,
    symptoms_to_check text[] NOT NULL DEFAULT '{}'::text[],
    confirmed_symptoms text[] NOT NULL DEFAULT '{}'::text[],
    current_symptom_index integer NOT NULL DEFAULT 0 CHECK (current_symptom_index >= 0),
    current_question_index integer NOT NULL DEFAULT 0 CHECK (current_question_index >= 0),
    asked_questions text[] NOT NULL DEFAULT '{}'::text[],
    answers jsonb NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(answers) = 'object'),
    adaptive_mode boolean NOT NULL DEFAULT FALSE,
    question_product_decisions jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(question_product_decisions) = 'array'),
    foods_to_include jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(foods_to_include) = 'array'),
    foods_to_avoid jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(foods_to_avoid) = 'array'),
    user_id uuid REFERENCES public.app_users(id) ON DELETE SET NULL,
    custom_title text,
    is_pinned boolean NOT NULL DEFAULT FALSE,
    health_issue_copy_from_symptom boolean NOT NULL DEFAULT FALSE,
    health_issue_is_derived_from_symptom boolean NOT NULL DEFAULT FALSE,
    derived_from_symptom_id text REFERENCES public.symptoms(id) ON DELETE SET NULL,
    derived_health_issue jsonb
        CHECK (derived_health_issue IS NULL OR jsonb_typeof(derived_health_issue) = 'object'),
    symptom_id text REFERENCES public.symptoms(id) ON DELETE SET NULL,
    current_option_index integer NOT NULL DEFAULT 0 CHECK (current_option_index >= 0),
    current_option_followup_index integer NOT NULL DEFAULT 0 CHECK (current_option_followup_index >= 0),
    selected_options jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(selected_options) = 'array'),
    product_id text REFERENCES public.products(id) ON DELETE SET NULL,
    remedy_id text REFERENCES public.remedies(id) ON DELETE SET NULL,
    food_id text REFERENCES public.foods(id) ON DELETE SET NULL,
    followup_turn_count integer NOT NULL DEFAULT 0 CHECK (followup_turn_count >= 0),
    followup_question_log jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(followup_question_log) = 'array'),
    followup_repeat_map jsonb NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(followup_repeat_map) = 'object'),
    followup_last_intent text,
    followup_last_route text,
    followup_closed boolean NOT NULL DEFAULT FALSE,
    last_intent text,
    last_intent_confidence float,
    last_intent_reason text,
    last_intent_evidence jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(last_intent_evidence) = 'array'),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW(),
    CONSTRAINT chat_sessions_track_requires_case_check CHECK (
        case_1_track IS NULL OR case_type = 1
    )
);

CREATE TABLE IF NOT EXISTS public.chat_messages (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id text NOT NULL REFERENCES public.chat_sessions(session_id) ON DELETE CASCADE,
    role text NOT NULL
        CHECK (role IN ('user', 'assistant', 'system')),
    content text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.llm_cache (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    cache_key text NOT NULL UNIQUE,
    cache_type text NOT NULL,
    response text NOT NULL,
    health_issue_name text,
    symptom_name text,
    hit_count integer NOT NULL DEFAULT 0 CHECK (hit_count >= 0),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW(),
    expires_at timestamptz
);

CREATE TABLE IF NOT EXISTS public.app_runtime_config (
    key text PRIMARY KEY,
    value_json jsonb NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(value_json) = 'object'),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

COMMIT;
