-- Migration: Create symptom_foods junction table
-- Description: Links symptoms to foods with relationship metadata

CREATE TABLE IF NOT EXISTS symptom_foods (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    symptom_id TEXT NOT NULL,
    food_id TEXT NOT NULL,
    relationship_type TEXT NOT NULL, -- e.g., 'helps', 'worsens'
    priority INTEGER DEFAULT 5,
    reason TEXT,
    notes TEXT,
    doc_html TEXT,
    doc_text TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now(),
    
    -- Ensure a symptom-food pair is unique
    CONSTRAINT symptom_foods_unique UNIQUE (symptom_id, food_id),
    
    -- Foreign key constraints
    CONSTRAINT fk_symptom_foods_symptom
        FOREIGN KEY (symptom_id)
        REFERENCES symptoms (id)
        ON DELETE CASCADE,
    
    CONSTRAINT fk_symptom_foods_food
        FOREIGN KEY (food_id)
        REFERENCES foods (id)
        ON DELETE CASCADE
);

-- Add indexes for performance
CREATE INDEX idx_symptom_foods_symptom_id ON symptom_foods (symptom_id);
CREATE INDEX idx_symptom_foods_food_id ON symptom_foods (food_id);
CREATE INDEX idx_symptom_foods_relationship_type ON symptom_foods (relationship_type);

-- Optional: trigger to update updated_at automatically
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_symptom_foods_updated_at
    BEFORE UPDATE ON symptom_foods
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();