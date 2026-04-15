BEGIN;

CREATE TABLE IF NOT EXISTS public.food_categories (
    id text PRIMARY KEY,
    name text NOT NULL,
    description text,
    icon text,
    display_order integer NOT NULL DEFAULT 0,
    status text NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'deprecated')),
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.foods (
    id text PRIMARY KEY,
    name text NOT NULL,
    category_id text REFERENCES public.food_categories(id) ON DELETE SET NULL,
    overview text NOT NULL,
    content_html text,
    content_text text,
    content_json jsonb,
    benefits text[] NOT NULL DEFAULT '{}'::text[],
    risks text[] NOT NULL DEFAULT '{}'::text[],
    nutritional_context jsonb NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(nutritional_context) = 'object'),
    preparation_tips text,
    serving_suggestions text,
    tags text[] NOT NULL DEFAULT '{}'::text[],
    aliases text[] NOT NULL DEFAULT '{}'::text[],
    image_url text,
    status text NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'published', 'deprecated')),
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.health_issue_foods (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    health_issue_id text NOT NULL REFERENCES public.health_issues(id) ON DELETE CASCADE,
    food_id text NOT NULL REFERENCES public.foods(id) ON DELETE CASCADE,
    relationship_type text NOT NULL
        CHECK (relationship_type IN ('include', 'avoid')),
    priority integer NOT NULL DEFAULT 5
        CHECK (priority BETWEEN 1 AND 10),
    reason text,
    notes text,
    doc_html text,
    doc_text text,
    created_at timestamptz NOT NULL DEFAULT NOW(),
    CONSTRAINT health_issue_foods_health_issue_food_key UNIQUE (health_issue_id, food_id)
);

CREATE TABLE IF NOT EXISTS public.food_symptoms (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    food_id text NOT NULL REFERENCES public.foods(id) ON DELETE CASCADE,
    symptom_id text NOT NULL REFERENCES public.symptoms(id) ON DELETE CASCADE,
    relationship_type text NOT NULL
        CHECK (relationship_type IN ('helps', 'worsens')),
    priority integer NOT NULL DEFAULT 5
        CHECK (priority BETWEEN 1 AND 10),
    reason text,
    notes text,
    doc_html text,
    doc_text text,
    created_at timestamptz NOT NULL DEFAULT NOW(),
    CONSTRAINT food_symptoms_food_symptom_key UNIQUE (food_id, symptom_id)
);

CREATE TABLE IF NOT EXISTS public.blog_posts (
    id text PRIMARY KEY,
    title text NOT NULL,
    slug text NOT NULL,
    excerpt text,
    content_md text NOT NULL DEFAULT '',
    content_html text,
    content_text text,
    content_json jsonb,
    cover_image_url text,
    status text NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'published', 'archived')),
    visibility text NOT NULL DEFAULT 'public'
        CHECK (visibility IN ('public', 'unlisted')),
    category_id text REFERENCES public.categories(id) ON DELETE SET NULL,
    health_issue_ids text[] NOT NULL DEFAULT '{}'::text[],
    symptom_ids text[] NOT NULL DEFAULT '{}'::text[],
    food_ids text[] NOT NULL DEFAULT '{}'::text[],
    product_ids text[] NOT NULL DEFAULT '{}'::text[],
    remedy_ids text[] NOT NULL DEFAULT '{}'::text[],
    tags text[] NOT NULL DEFAULT '{}'::text[],
    reading_time_minutes integer CHECK (reading_time_minutes IS NULL OR reading_time_minutes > 0),
    seo_title text,
    seo_description text,
    sources jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(sources) = 'array'),
    medical_disclaimer text NOT NULL DEFAULT 'This content is for educational purposes only and is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition.',
    author_user_id text,
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.videos (
    id text PRIMARY KEY,
    title text NOT NULL,
    slug text NOT NULL,
    description text,
    source_type text NOT NULL
        CHECK (source_type IN ('youtube', 'vimeo', 'self_hosted')),
    source_url text NOT NULL,
    embed_url text,
    thumbnail_url text,
    duration_seconds integer CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
    transcript_text text,
    status text NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'published', 'archived')),
    category_id text REFERENCES public.categories(id) ON DELETE SET NULL,
    health_issue_ids text[] NOT NULL DEFAULT '{}'::text[],
    symptom_ids text[] NOT NULL DEFAULT '{}'::text[],
    tags text[] NOT NULL DEFAULT '{}'::text[],
    sources jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(sources) = 'array'),
    medical_disclaimer text NOT NULL DEFAULT 'This video is for educational purposes only and is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition.',
    created_by_user_id text,
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.doctors (
    id text PRIMARY KEY,
    full_name text NOT NULL,
    display_name text,
    photo_url text,
    credentials text,
    bio text,
    specialty_category_ids text[] NOT NULL DEFAULT '{}'::text[],
    health_issue_ids text[] NOT NULL DEFAULT '{}'::text[],
    languages text[] NOT NULL DEFAULT '{}'::text[],
    country text,
    city text,
    consultation_modes text[] NOT NULL DEFAULT '{}'::text[],
    consultation_fee_note text,
    booking_url text,
    license_number text,
    license_region text,
    years_experience integer CHECK (years_experience IS NULL OR years_experience >= 0),
    status text NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'inactive')),
    is_featured boolean NOT NULL DEFAULT FALSE,
    sort_order integer NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.consultation_requests (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    public_request_id text NOT NULL UNIQUE,
    status text NOT NULL DEFAULT 'created'
        CHECK (status IN ('created', 'scheduled', 'cancelled', 'appeared', 'completed')),
    preferred_contact_method text
        CHECK (preferred_contact_method IS NULL OR preferred_contact_method IN ('email', 'phone', 'whatsapp', 'none')),
    name text,
    email text,
    phone text,
    timezone text,
    preferred_datetime timestamptz,
    notes text,
    category_id text REFERENCES public.categories(id) ON DELETE SET NULL,
    health_issue_id text REFERENCES public.health_issues(id) ON DELETE SET NULL,
    symptom_ids text[] NOT NULL DEFAULT '{}'::text[],
    doctor_id text REFERENCES public.doctors(id) ON DELETE SET NULL,
    consent_to_store_data boolean NOT NULL DEFAULT FALSE,
    internal_notes text,
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW(),
    CONSTRAINT consultation_requests_contact_method_check CHECK (
        preferred_contact_method IS NULL
        OR preferred_contact_method = 'none'
        OR (preferred_contact_method = 'email' AND email IS NOT NULL)
        OR (preferred_contact_method IN ('phone', 'whatsapp') AND phone IS NOT NULL)
    )
);

CREATE TABLE IF NOT EXISTS public.anonymous_submissions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    type text NOT NULL
        CHECK (type IN ('story', 'feedback', 'correction')),
    content text NOT NULL,
    related_health_issue_ids text[] NOT NULL DEFAULT '{}'::text[],
    related_symptom_ids text[] NOT NULL DEFAULT '{}'::text[],
    contact_email text,
    consent boolean NOT NULL DEFAULT FALSE,
    status text NOT NULL DEFAULT 'new'
        CHECK (status IN ('new', 'reviewed', 'approved', 'rejected')),
    admin_notes text,
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

COMMIT;
