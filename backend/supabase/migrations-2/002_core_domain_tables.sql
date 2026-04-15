BEGIN;

CREATE TABLE IF NOT EXISTS public.categories (
    id text PRIMARY KEY,
    name text NOT NULL,
    description text,
    parent_category_id text REFERENCES public.categories(id) ON DELETE SET NULL,
    content_html text,
    content_text text,
    content_json jsonb,
    status text NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'deprecated')),
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.symptoms (
    id text PRIMARY KEY,
    name text NOT NULL,
    overview text NOT NULL,
    category_id text NOT NULL REFERENCES public.categories(id),
    patient_phrases text[] NOT NULL DEFAULT '{}'::text[],
    synonyms text[] NOT NULL DEFAULT '{}'::text[],
    baseline_priority integer CHECK (baseline_priority IS NULL OR baseline_priority >= 1),
    linked_products jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(linked_products) = 'array'),
    linked_remedies jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(linked_remedies) = 'array'),
    content_html text,
    content_text text,
    content_json jsonb,
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.health_issues (
    id text PRIMARY KEY,
    name text NOT NULL,
    category_id text NOT NULL REFERENCES public.categories(id),
    category_doc_html text,
    category_doc_text text,
    why_do_i_have_html text,
    why_do_i_have_text text,
    overview text NOT NULL,
    content_html text,
    content_text text,
    content_json jsonb,
    aliases text[] NOT NULL DEFAULT '{}'::text[],
    severity_class text
        CHECK (severity_class IS NULL OR severity_class IN ('mild', 'moderate', 'severe', 'critical')),
    red_flag_ids text[] NOT NULL DEFAULT '{}'::text[],
    baseline_product_ids text[] NOT NULL DEFAULT '{}'::text[],
    baseline_remedy_ids text[] NOT NULL DEFAULT '{}'::text[],
    baseline_product_docs jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(baseline_product_docs) = 'array'),
    baseline_remedy_docs jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(baseline_remedy_docs) = 'array'),
    questions jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(questions) = 'array'),
    status text NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'published', 'deprecated')),
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.products (
    id text PRIMARY KEY,
    name text NOT NULL,
    category_id text NOT NULL REFERENCES public.categories(id),
    brand text,
    npn text,
    formulation jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(formulation) = 'array'),
    warnings text[] NOT NULL DEFAULT '{}'::text[],
    recommended_dosage text,
    duration_of_use text,
    directions text,
    flags jsonb NOT NULL DEFAULT '{"educational_only": false, "rx_reference": false}'::jsonb
        CHECK (jsonb_typeof(flags) = 'object'),
    linked_symptoms jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(linked_symptoms) = 'array'),
    content_html text,
    content_text text,
    content_json jsonb,
    image_urls text[] NOT NULL DEFAULT '{}'::text[],
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.remedies (
    id text PRIMARY KEY,
    name text NOT NULL,
    category_id text NOT NULL REFERENCES public.categories(id),
    action_type text NOT NULL
        CHECK (action_type IN ('oral', 'topical', 'rest', 'hydration', 'diet', 'exercise', 'monitoring', 'breathing', 'other')),
    instructions text NOT NULL,
    dosage_amount text,
    duration text,
    warnings text[] NOT NULL DEFAULT '{}'::text[],
    linked_symptoms jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(linked_symptoms) = 'array'),
    content_html text,
    content_text text,
    content_json jsonb,
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.red_flags (
    id text PRIMARY KEY,
    name text NOT NULL,
    category_id text NOT NULL REFERENCES public.categories(id),
    urgency text NOT NULL
        CHECK (urgency IN ('urgent', 'emergency', 'clinician_soon')),
    message text NOT NULL,
    triggers jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(triggers) = 'array'),
    linked_symptoms jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(linked_symptoms) = 'array'),
    version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.disease_symptoms (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    disease_id text NOT NULL REFERENCES public.health_issues(id) ON DELETE CASCADE,
    symptom_id text NOT NULL REFERENCES public.symptoms(id) ON DELETE CASCADE,
    weight numeric(4,3) NOT NULL DEFAULT 0.500
        CHECK (weight >= 0 AND weight <= 1),
    is_hallmark boolean NOT NULL DEFAULT FALSE,
    typical text NOT NULL DEFAULT 'common'
        CHECK (typical IN ('common', 'less_common')),
    doc_hi_sym_html text,
    doc_hi_sym_text text,
    doc_ingredient_chunks jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(doc_ingredient_chunks) = 'array'),
    doc_remedy_chunks jsonb NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(doc_remedy_chunks) = 'array'),
    created_at timestamptz NOT NULL DEFAULT NOW(),
    CONSTRAINT disease_symptoms_disease_symptom_key UNIQUE (disease_id, symptom_id)
);

COMMIT;
