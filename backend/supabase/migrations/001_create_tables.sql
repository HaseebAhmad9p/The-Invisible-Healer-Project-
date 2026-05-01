-- ============================================
-- Migration 001: Create Core Tables
-- The Invisible Healer - PostgreSQL Schema
-- ============================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================
-- CATEGORIES TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS categories (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    parent_category_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
    content_html TEXT,
    content_text TEXT,
    content_json JSONB,
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'deprecated')),
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- SYMPTOMS TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS symptoms (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    overview TEXT NOT NULL,
    category_id TEXT REFERENCES categories(id),
    patient_phrases TEXT[] DEFAULT '{}',
    synonyms TEXT[] DEFAULT '{}',
    baseline_priority INTEGER,
    questions JSONB DEFAULT '[]',
    linked_products JSONB DEFAULT '[]',
    linked_remedies JSONB DEFAULT '[]',
    content_html TEXT,
    content_text TEXT,
    content_json JSONB,
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- HEALTH ISSUES TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS health_issues (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category_id TEXT REFERENCES categories(id),
    category_doc_html TEXT,
    category_doc_text TEXT,
    overview TEXT NOT NULL,
    content_html TEXT,
    content_text TEXT,
    content_json JSONB,
    aliases TEXT[] DEFAULT '{}',
    severity_class TEXT CHECK (severity_class IN ('mild', 'moderate', 'severe', 'critical')),
    red_flag_ids TEXT[] DEFAULT '{}',
    baseline_product_ids TEXT[] DEFAULT '{}',
    baseline_remedy_ids TEXT[] DEFAULT '{}',
    baseline_product_docs JSONB DEFAULT '[]',
    baseline_remedy_docs JSONB DEFAULT '[]',
    status TEXT DEFAULT 'draft' CHECK (status IN ('draft', 'published', 'deprecated')),
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- PRODUCTS TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category_id TEXT REFERENCES categories(id),
    brand TEXT,
    npn TEXT,
    formulation JSONB DEFAULT '[]',
    warnings TEXT[] DEFAULT '{}',
    recommended_dosage TEXT,
    duration_of_use TEXT,
    directions TEXT,
    flags JSONB DEFAULT '{"educational_only": false, "rx_reference": false}',
    linked_symptoms JSONB DEFAULT '[]', -- legacy, kept for backward compatibility
    content_html TEXT,
    content_text TEXT,
    content_json JSONB,
    image_urls TEXT[] DEFAULT '{}',
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- REMEDIES TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS remedies (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category_id TEXT REFERENCES categories(id),
    action_type TEXT NOT NULL CHECK (action_type IN (
        'oral', 'topical', 'rest', 'hydration', 'diet',
        'exercise', 'monitoring', 'breathing', 'other'
    )),
    instructions TEXT NOT NULL,
    dosage_amount TEXT,
    duration TEXT,
    warnings TEXT[] DEFAULT '{}',
    linked_symptoms JSONB DEFAULT '[]', -- legacy, kept for backward compatibility
    content_html TEXT,
    content_text TEXT,
    content_json JSONB,
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- RED FLAGS TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS red_flags (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category_id TEXT REFERENCES categories(id),
    urgency TEXT NOT NULL CHECK (urgency IN ('urgent', 'emergency', 'clinician_soon')),
    message TEXT NOT NULL,
    triggers JSONB DEFAULT '[]',
    linked_symptoms JSONB DEFAULT '[]',
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- DISEASE-SYMPTOMS LINK TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS disease_symptoms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    disease_id TEXT NOT NULL REFERENCES health_issues(id) ON DELETE CASCADE,
    symptom_id TEXT NOT NULL REFERENCES symptoms(id) ON DELETE CASCADE,
    weight DECIMAL(3,2) DEFAULT 0.5 CHECK (weight >= 0 AND weight <= 1),
    is_hallmark BOOLEAN DEFAULT FALSE,
    typical TEXT DEFAULT 'common' CHECK (typical IN ('common', 'less_common')),
    doc_hi_sym_html TEXT,
    doc_hi_sym_text TEXT,
    doc_ingredient_chunks JSONB DEFAULT '[]',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(disease_id, symptom_id)
);

-- ============================================
-- CHAT SESSIONS TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS chat_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id TEXT UNIQUE NOT NULL,
    case_type INTEGER CHECK (case_type IN (1, 2)),
    phase TEXT DEFAULT 'initial',
    health_issue_id TEXT REFERENCES health_issues(id),
    disease_id TEXT,
    symptoms_to_check TEXT[] DEFAULT '{}',
    confirmed_symptoms TEXT[] DEFAULT '{}',
    current_symptom_index INTEGER DEFAULT 0,
    current_question_index INTEGER DEFAULT 0,
    asked_questions TEXT[] DEFAULT '{}',
    answers JSONB DEFAULT '{}',
    adaptive_mode BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- CHAT MESSAGES TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS chat_messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- LLM CACHE TABLE
-- ============================================
CREATE TABLE IF NOT EXISTS llm_cache (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cache_key TEXT UNIQUE NOT NULL,
    cache_type TEXT NOT NULL,
    response TEXT NOT NULL,
    health_issue_name TEXT,
    symptom_name TEXT,
    hit_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ
);
