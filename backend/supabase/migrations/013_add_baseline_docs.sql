-- Add JSONB doc fields for baseline products and remedies on health issues.
-- baseline_product_docs: per-product docs with optional per-ingredient chunks
--   stored as JSONB array: [{product_id, doc_html, doc_text, ingredient_chunks: [{ingredient, amount, doc_html, doc_text}]}]
-- baseline_remedy_docs: per-remedy docs (no ingredients)
--   stored as JSONB array: [{remedy_id, doc_html, doc_text}]

ALTER TABLE health_issues
    ADD COLUMN IF NOT EXISTS baseline_product_docs JSONB DEFAULT '[]',
    ADD COLUMN IF NOT EXISTS baseline_remedy_docs JSONB DEFAULT '[]';
