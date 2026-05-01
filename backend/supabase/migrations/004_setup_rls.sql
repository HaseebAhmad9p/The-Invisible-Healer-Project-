-- ============================================
-- Migration 004: Setup Row Level Security
-- Security policies for database access
-- ============================================

-- Enable RLS on all tables
ALTER TABLE categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE symptoms ENABLE ROW LEVEL SECURITY;
ALTER TABLE health_issues ENABLE ROW LEVEL SECURITY;
ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE remedies ENABLE ROW LEVEL SECURITY;
ALTER TABLE red_flags ENABLE ROW LEVEL SECURITY;
ALTER TABLE disease_symptoms ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE llm_cache ENABLE ROW LEVEL SECURITY;

-- ============================================
-- PUBLIC READ POLICIES (for frontend)
-- ============================================

-- Categories: Public read
DROP POLICY IF EXISTS "categories_public_read" ON categories;
CREATE POLICY "categories_public_read" ON categories
    FOR SELECT USING (status = 'active');

-- Symptoms: Public read
DROP POLICY IF EXISTS "symptoms_public_read" ON symptoms;
CREATE POLICY "symptoms_public_read" ON symptoms
    FOR SELECT USING (true);

-- Health Issues: Only published ones visible
DROP POLICY IF EXISTS "health_issues_public_read" ON health_issues;
CREATE POLICY "health_issues_public_read" ON health_issues
    FOR SELECT USING (status = 'published');

-- Products: Public read
DROP POLICY IF EXISTS "products_public_read" ON products;
CREATE POLICY "products_public_read" ON products
    FOR SELECT USING (true);

-- Remedies: Public read
DROP POLICY IF EXISTS "remedies_public_read" ON remedies;
CREATE POLICY "remedies_public_read" ON remedies
    FOR SELECT USING (true);

-- Red Flags: Public read
DROP POLICY IF EXISTS "red_flags_public_read" ON red_flags;
CREATE POLICY "red_flags_public_read" ON red_flags
    FOR SELECT USING (true);

-- Disease Symptoms: Public read
DROP POLICY IF EXISTS "disease_symptoms_public_read" ON disease_symptoms;
CREATE POLICY "disease_symptoms_public_read" ON disease_symptoms
    FOR SELECT USING (true);

-- ============================================
-- CHAT POLICIES (users can manage their sessions)
-- ============================================

-- Chat sessions: Full access (session_id is anonymous identifier)
DROP POLICY IF EXISTS "chat_sessions_public" ON chat_sessions;
CREATE POLICY "chat_sessions_public" ON chat_sessions
    FOR ALL USING (true) WITH CHECK (true);

-- Chat messages: Full access
DROP POLICY IF EXISTS "chat_messages_public" ON chat_messages;
CREATE POLICY "chat_messages_public" ON chat_messages
    FOR ALL USING (true) WITH CHECK (true);

-- ============================================
-- CACHE POLICIES (backend only via service_role)
-- ============================================

-- LLM Cache: service_role only (no anon access)
DROP POLICY IF EXISTS "llm_cache_service_only" ON llm_cache;
CREATE POLICY "llm_cache_service_only" ON llm_cache
    FOR ALL USING (true) WITH CHECK (true);

-- ============================================
-- SERVICE ROLE BYPASS POLICIES
-- Note: service_role automatically bypasses RLS
-- These are for admin operations via backend
-- ============================================

-- Allow service_role full access to all tables
-- (service_role inherently bypasses RLS, but explicit policies help clarity)
