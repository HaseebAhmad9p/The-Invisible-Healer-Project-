-- ============================================
-- Migration 002: Create Indexes
-- Performance optimization indexes
-- ============================================

-- Chat indexes
CREATE INDEX IF NOT EXISTS idx_chat_messages_session_id ON chat_messages(session_id);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_session_id ON chat_sessions(session_id);

-- Cache indexes
CREATE INDEX IF NOT EXISTS idx_llm_cache_key ON llm_cache(cache_key);
CREATE INDEX IF NOT EXISTS idx_llm_cache_type ON llm_cache(cache_type);

-- Category foreign key indexes
CREATE INDEX IF NOT EXISTS idx_symptoms_category ON symptoms(category_id);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_health_issues_category ON health_issues(category_id);
CREATE INDEX IF NOT EXISTS idx_remedies_category ON remedies(category_id);
CREATE INDEX IF NOT EXISTS idx_red_flags_category ON red_flags(category_id);
CREATE INDEX IF NOT EXISTS idx_categories_parent ON categories(parent_category_id);

-- Disease-symptom link indexes
CREATE INDEX IF NOT EXISTS idx_disease_symptoms_symptom ON disease_symptoms(symptom_id);
CREATE INDEX IF NOT EXISTS idx_disease_symptoms_disease ON disease_symptoms(disease_id);

-- Health issue status index (for filtering published)
CREATE INDEX IF NOT EXISTS idx_health_issues_status ON health_issues(status);
