-- Migration: Add food_id to chat_sessions table
-- Description: Adds a column to store the current food ID for the food flow (case_1_track = 'food').

-- Add food_id column if it doesn't exist
ALTER TABLE chat_sessions
ADD COLUMN IF NOT EXISTS food_id TEXT;

-- (Optional) Ensure case_1_track and case_3_track exist – they should already be present from earlier migrations.
-- If they are missing, uncomment the following lines:
-- ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS case_1_track TEXT;
-- ALTER TABLE chat_sessions ADD COLUMN IF NOT EXISTS case_3_track TEXT;

-- Note: This migration is idempotent and can be run safely even if the column already exists.