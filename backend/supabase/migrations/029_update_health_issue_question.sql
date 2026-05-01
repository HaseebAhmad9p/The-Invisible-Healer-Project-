-- Add top-level questions column to health_issues
ALTER TABLE health_issues
ADD COLUMN IF NOT EXISTS questions JSONB NOT NULL DEFAULT '[]'::jsonb;