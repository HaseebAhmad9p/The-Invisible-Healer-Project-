-- Add symptom-based product/remedy links
ALTER TABLE symptoms
    ADD COLUMN IF NOT EXISTS linked_products JSONB DEFAULT '[]',
    ADD COLUMN IF NOT EXISTS linked_remedies JSONB DEFAULT '[]';
