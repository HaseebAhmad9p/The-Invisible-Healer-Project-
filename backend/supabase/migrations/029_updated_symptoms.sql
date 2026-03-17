-- ============================================
-- Add foods_to_include and foods_to_avoid to symptoms
-- ============================================

ALTER TABLE symptoms
ADD COLUMN IF NOT EXISTS foods_to_include jsonb NOT NULL DEFAULT '[]'::jsonb,
ADD COLUMN IF NOT EXISTS foods_to_avoid jsonb NOT NULL DEFAULT '[]'::jsonb;