-- ============================================
-- Migration 009: Upgrade Blog Posts Content Model
-- Adds HTML/JSON/text columns and relaxes content_md constraint
-- ============================================

ALTER TABLE blog_posts
    ADD COLUMN IF NOT EXISTS content_html TEXT,
    ADD COLUMN IF NOT EXISTS content_text TEXT,
    ADD COLUMN IF NOT EXISTS content_json JSONB;

ALTER TABLE blog_posts
    ALTER COLUMN content_md DROP NOT NULL;

-- Backfill derived fields from legacy content_md (HTML stored previously)
UPDATE blog_posts
SET content_html = content_md
WHERE content_html IS NULL AND content_md IS NOT NULL;

UPDATE blog_posts
SET content_text = btrim(regexp_replace(regexp_replace(content_html, '<[^>]+>', ' ', 'g'), '\s+', ' ', 'g'))
WHERE content_text IS NULL AND content_html IS NOT NULL;
