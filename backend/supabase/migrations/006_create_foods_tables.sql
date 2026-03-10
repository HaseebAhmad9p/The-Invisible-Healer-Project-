-- ============================================
-- Migration 006: Create Foods System Tables
-- The Invisible Healer - Food Knowledge Base
-- ============================================

-- ============================================
-- FOOD CATEGORIES TABLE
-- Separate from general categories for food-specific organization
-- ============================================
CREATE TABLE IF NOT EXISTS food_categories (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    icon TEXT,  -- Optional icon identifier for UI
    display_order INTEGER DEFAULT 0,
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'deprecated')),
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- FOODS TABLE
-- Core food entity with rich metadata
-- ============================================
CREATE TABLE IF NOT EXISTS foods (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category_id TEXT REFERENCES food_categories(id),
    overview TEXT NOT NULL,  -- Detailed description
    content_html TEXT,
    content_text TEXT,
    content_json JSONB,

    -- Benefits and risks as arrays for flexibility
    benefits TEXT[] DEFAULT '{}',
    risks TEXT[] DEFAULT '{}',

    -- Nutritional context as flexible JSONB
    -- Example: {"high_sugar": true, "inflammatory": false, "cooling": true, "heating": false,
    --           "high_fiber": true, "high_protein": false, "antioxidant_rich": true}
    nutritional_context JSONB DEFAULT '{}',

    -- Additional metadata
    preparation_tips TEXT,  -- How to consume for best results
    serving_suggestions TEXT,  -- Recommended portions/combinations

    -- Tags for searchability
    tags TEXT[] DEFAULT '{}',

    -- Aliases/alternative names (e.g., "Coriander" = "Cilantro")
    aliases TEXT[] DEFAULT '{}',

    -- Image storage
    image_url TEXT,  -- URL to image in Supabase storage

    -- Status management
    status TEXT DEFAULT 'draft' CHECK (status IN ('draft', 'published', 'deprecated')),

    -- Version tracking
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- HEALTH_ISSUE_FOODS LINK TABLE
-- Many-to-many relationship between health issues and foods
-- ============================================
CREATE TABLE IF NOT EXISTS health_issue_foods (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    health_issue_id TEXT NOT NULL REFERENCES health_issues(id) ON DELETE CASCADE,
    food_id TEXT NOT NULL REFERENCES foods(id) ON DELETE CASCADE,

    -- Relationship type: whether to include or avoid this food
    relationship_type TEXT NOT NULL CHECK (relationship_type IN ('include', 'avoid')),

    -- Priority for display ordering (1 = highest priority)
    priority INTEGER DEFAULT 5 CHECK (priority >= 1 AND priority <= 10),

    -- Explanation of why this food is good/bad for the condition
    reason TEXT,

    -- Additional notes for context
    notes TEXT,

    -- Optional documentation chunk for this link
    doc_html TEXT,
    doc_text TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    -- Ensure unique combination of health issue and food
    UNIQUE(health_issue_id, food_id)
);

-- ============================================
-- FOOD_SYMPTOMS LINK TABLE
-- Foods can directly help or worsen specific symptoms
-- ============================================
CREATE TABLE IF NOT EXISTS food_symptoms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    food_id TEXT NOT NULL REFERENCES foods(id) ON DELETE CASCADE,
    symptom_id TEXT NOT NULL REFERENCES symptoms(id) ON DELETE CASCADE,

    -- Relationship type: whether this food helps or worsens the symptom
    relationship_type TEXT NOT NULL CHECK (relationship_type IN ('helps', 'worsens')),

    -- Priority for recommendations
    priority INTEGER DEFAULT 5 CHECK (priority >= 1 AND priority <= 10),

    -- Explanation
    reason TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    -- Ensure unique combination
    UNIQUE(food_id, symptom_id)
);

-- ============================================
-- INDEXES FOR PERFORMANCE
-- ============================================

-- Foods table indexes
CREATE INDEX IF NOT EXISTS idx_foods_category ON foods(category_id);
CREATE INDEX IF NOT EXISTS idx_foods_status ON foods(status);
CREATE INDEX IF NOT EXISTS idx_foods_name ON foods(name);
CREATE INDEX IF NOT EXISTS idx_foods_tags ON foods USING GIN(tags);

-- Health issue foods link indexes
CREATE INDEX IF NOT EXISTS idx_health_issue_foods_health_issue ON health_issue_foods(health_issue_id);
CREATE INDEX IF NOT EXISTS idx_health_issue_foods_food ON health_issue_foods(food_id);
CREATE INDEX IF NOT EXISTS idx_health_issue_foods_type ON health_issue_foods(relationship_type);
CREATE INDEX IF NOT EXISTS idx_health_issue_foods_priority ON health_issue_foods(priority);

-- Food symptoms link indexes
CREATE INDEX IF NOT EXISTS idx_food_symptoms_food ON food_symptoms(food_id);
CREATE INDEX IF NOT EXISTS idx_food_symptoms_symptom ON food_symptoms(symptom_id);
CREATE INDEX IF NOT EXISTS idx_food_symptoms_type ON food_symptoms(relationship_type);

-- ============================================
-- TRIGGERS FOR UPDATED_AT
-- ============================================

-- Food categories trigger
CREATE TRIGGER update_food_categories_updated_at
    BEFORE UPDATE ON food_categories
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Foods trigger
CREATE TRIGGER update_foods_updated_at
    BEFORE UPDATE ON foods
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- ROW LEVEL SECURITY (RLS)
-- ============================================

-- Enable RLS on new tables
ALTER TABLE food_categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE foods ENABLE ROW LEVEL SECURITY;
ALTER TABLE health_issue_foods ENABLE ROW LEVEL SECURITY;
ALTER TABLE food_symptoms ENABLE ROW LEVEL SECURITY;

-- Food categories policies
CREATE POLICY "Allow public read access to food_categories"
    ON food_categories FOR SELECT
    USING (true);

CREATE POLICY "Allow service role full access to food_categories"
    ON food_categories FOR ALL
    USING (auth.role() = 'service_role');

-- Foods policies
CREATE POLICY "Allow public read access to foods"
    ON foods FOR SELECT
    USING (true);

CREATE POLICY "Allow service role full access to foods"
    ON foods FOR ALL
    USING (auth.role() = 'service_role');

-- Health issue foods policies
CREATE POLICY "Allow public read access to health_issue_foods"
    ON health_issue_foods FOR SELECT
    USING (true);

CREATE POLICY "Allow service role full access to health_issue_foods"
    ON health_issue_foods FOR ALL
    USING (auth.role() = 'service_role');

-- Food symptoms policies
CREATE POLICY "Allow public read access to food_symptoms"
    ON food_symptoms FOR SELECT
    USING (true);

CREATE POLICY "Allow service role full access to food_symptoms"
    ON food_symptoms FOR ALL
    USING (auth.role() = 'service_role');

-- ============================================
-- GRANTS
-- ============================================

-- Grant permissions to authenticated and anon roles
GRANT SELECT ON food_categories TO anon, authenticated;
GRANT SELECT ON foods TO anon, authenticated;
GRANT SELECT ON health_issue_foods TO anon, authenticated;
GRANT SELECT ON food_symptoms TO anon, authenticated;

-- Service role gets full access
GRANT ALL ON food_categories TO service_role;
GRANT ALL ON foods TO service_role;
GRANT ALL ON health_issue_foods TO service_role;
GRANT ALL ON food_symptoms TO service_role;
