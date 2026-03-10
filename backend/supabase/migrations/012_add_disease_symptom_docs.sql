-- Add document fields to disease_symptoms for relationship documentation
-- doc_hi_sym: documents the relation of the symptom with the health issue
-- doc_ingredient_chunks: per-ingredient docs for products treating this symptom/health-issue
--   stored as JSONB array: [{product_id, ingredients: [{ingredient, amount, doc_html, doc_text}]}]

ALTER TABLE disease_symptoms
    ADD COLUMN IF NOT EXISTS doc_hi_sym_html TEXT,
    ADD COLUMN IF NOT EXISTS doc_hi_sym_text TEXT,
    ADD COLUMN IF NOT EXISTS doc_ingredient_chunks JSONB DEFAULT '[]';
