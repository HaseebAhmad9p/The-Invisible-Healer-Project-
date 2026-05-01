-- ============================================
-- Migration 005: Grant Role Permissions
-- Database role access control
-- ============================================

-- ============================================
-- SERVICE_ROLE (Backend - Full Access)
-- ============================================
GRANT USAGE ON SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO service_role;

-- ============================================
-- ANON (Public/Unauthenticated - Limited Access)
-- ============================================
GRANT USAGE ON SCHEMA public TO anon;

-- Read-only access to public data
GRANT SELECT ON categories TO anon;
GRANT SELECT ON symptoms TO anon;
GRANT SELECT ON health_issues TO anon;
GRANT SELECT ON products TO anon;
GRANT SELECT ON remedies TO anon;
GRANT SELECT ON red_flags TO anon;
GRANT SELECT ON disease_symptoms TO anon;

-- Full access to chat (anonymous sessions)
GRANT SELECT, INSERT, UPDATE, DELETE ON chat_sessions TO anon;
GRANT SELECT, INSERT ON chat_messages TO anon;

-- Sequence access for inserts
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO anon;

-- ============================================
-- AUTHENTICATED (Logged-in Users - Same as Anon for now)
-- ============================================
GRANT USAGE ON SCHEMA public TO authenticated;

-- Read-only access to public data
GRANT SELECT ON categories TO authenticated;
GRANT SELECT ON symptoms TO authenticated;
GRANT SELECT ON health_issues TO authenticated;
GRANT SELECT ON products TO authenticated;
GRANT SELECT ON remedies TO authenticated;
GRANT SELECT ON red_flags TO authenticated;
GRANT SELECT ON disease_symptoms TO authenticated;

-- Full access to chat
GRANT SELECT, INSERT, UPDATE, DELETE ON chat_sessions TO authenticated;
GRANT SELECT, INSERT ON chat_messages TO authenticated;

-- Sequence access
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO authenticated;
