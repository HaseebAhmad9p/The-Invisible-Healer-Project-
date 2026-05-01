-- Migration: recreate symptom_foods junction table
-- Description: Creates the symptom_foods table linking symptoms to foods
-- with metadata, and removes the redundant JSON columns from symptoms.

-- 1. Drop existing table if present (to start fresh)
DROP TABLE IF EXISTS symptom_foods CASCADE;

-- 2. Create the junction table
CREATE TABLE symptom_foods (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    symptom_id TEXT NOT NULL,
    food_id TEXT NOT NULL,
    relationship_type TEXT NOT NULL CHECK (relationship_type IN ('helps', 'worsens')),
    priority INTEGER DEFAULT 5,
    reason TEXT,
    notes TEXT,
    doc_html TEXT,
    doc_text TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now(),

    -- Ensure a symptom–food pair is unique
    CONSTRAINT symptom_foods_unique UNIQUE (symptom_id, food_id),

    -- Foreign keys
    CONSTRAINT fk_symptom_foods_symptom
        FOREIGN KEY (symptom_id)
        REFERENCES symptoms (id)
        ON DELETE CASCADE,

    CONSTRAINT fk_symptom_foods_food
        FOREIGN KEY (food_id)
        REFERENCES foods (id)
        ON DELETE CASCADE
);

-- 3. Add indexes for performance
CREATE INDEX idx_symptom_foods_symptom_id ON symptom_foods (symptom_id);
CREATE INDEX idx_symptom_foods_food_id ON symptom_foods (food_id);
CREATE INDEX idx_symptom_foods_relationship_type ON symptom_foods (relationship_type);

-- 4. Create trigger function for updated_at (if not already present)
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 5. Apply trigger to symptom_foods
DROP TRIGGER IF EXISTS update_symptom_foods_updated_at ON symptom_foods;
CREATE TRIGGER update_symptom_foods_updated_at
    BEFORE UPDATE ON symptom_foods
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 6. Remove the redundant JSON columns from symptoms (if they exist)
ALTER TABLE symptoms DROP COLUMN IF EXISTS foods_to_include;
ALTER TABLE symptoms DROP COLUMN IF EXISTS foods_to_avoid;

-- Note: If you have existing data in the JSON columns and wish to migrate it,
-- run the following INSERT statements after verifying the table is empty:
--
-- -- Migrate include foods
-- INSERT INTO symptom_foods (symptom_id, food_id, relationship_type, priority, reason, doc_html, doc_text)
-- SELECT
--     s.id,
--     elem->>'food_id',
--     'helps',
--     COALESCE((elem->>'priority')::INTEGER, 5),
--     elem->>'reason',
--     elem->>'doc_html',
--     elem->>'doc_text'
-- FROM symptoms s,
--      jsonb_array_elements(s.foods_to_include) AS elem
-- WHERE jsonb_array_length(s.foods_to_include) > 0;
--
-- -- Migrate avoid foods
-- INSERT INTO symptom_foods (symptom_id, food_id, relationship_type, priority, reason, doc_html, doc_text)
-- SELECT
--     s.id,
--     elem->>'food_id',
--     'worsens',
--     COALESCE((elem->>'priority')::INTEGER, 5),
--     elem->>'reason',
--     elem->>'doc_html',
--     elem->>'doc_text'
-- FROM symptoms s,
--      jsonb_array_elements(s.foods_to_avoid) AS elem
-- WHERE jsonb_array_length(s.foods_to_avoid) > 0;
--
-- After migration, you may drop the JSON columns (already done above).