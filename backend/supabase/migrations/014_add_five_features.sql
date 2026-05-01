-- Feature 2: Category relationship doc on health issues
ALTER TABLE health_issues
    ADD COLUMN IF NOT EXISTS category_doc_html TEXT,
    ADD COLUMN IF NOT EXISTS category_doc_text TEXT;

-- Feature 3: Category hierarchy (parent-child nesting)
ALTER TABLE categories
    ADD COLUMN IF NOT EXISTS parent_category_id TEXT REFERENCES categories(id) ON DELETE SET NULL;

-- Feature 5: Food docs on HI-food links
ALTER TABLE health_issue_foods
    ADD COLUMN IF NOT EXISTS doc_html TEXT,
    ADD COLUMN IF NOT EXISTS doc_text TEXT;

-- Features 1 and 4 require no migration:
--   Feature 1 (dosage): lives inside JSONB columns (baseline_product_docs, doc_ingredient_chunks)
--   Feature 4 (symptom-level docs): lives inside JSONB columns (linked_products/linked_remedies on symptoms)
