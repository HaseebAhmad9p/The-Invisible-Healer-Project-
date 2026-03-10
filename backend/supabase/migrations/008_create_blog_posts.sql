-- ============================================
-- Migration 008: Create Blog Posts Table
-- The Invisible Healer - Blogs
-- ============================================

-- ============================================
-- BLOG POSTS TABLE
-- Health education articles with rich linking
-- ============================================
CREATE TABLE IF NOT EXISTS blog_posts (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    excerpt TEXT,
    content_md TEXT,
    content_html TEXT,
    content_text TEXT,
    content_json JSONB,
    cover_image_url TEXT,
    status TEXT DEFAULT 'draft' CHECK (status IN ('draft', 'published', 'archived')),
    visibility TEXT DEFAULT 'public' CHECK (visibility IN ('public', 'unlisted')),

    -- Linking to existing entities
    category_id TEXT REFERENCES categories(id),
    health_issue_ids TEXT[] DEFAULT '{}',
    symptom_ids TEXT[] DEFAULT '{}',
    food_ids TEXT[] DEFAULT '{}',
    product_ids TEXT[] DEFAULT '{}',
    remedy_ids TEXT[] DEFAULT '{}',

    -- Metadata
    tags TEXT[] DEFAULT '{}',
    reading_time_minutes INTEGER,

    -- SEO
    seo_title TEXT,
    seo_description TEXT,

    -- Sources/Citations as JSONB array
    -- Format: [{title, publisher, url, date}]
    sources JSONB DEFAULT '[]',

    -- Required medical disclaimer
    medical_disclaimer TEXT NOT NULL DEFAULT 'This content is for educational purposes only and is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition.',

    -- Authorship
    author_user_id TEXT,

    -- Versioning
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Blog posts indexes
CREATE UNIQUE INDEX IF NOT EXISTS idx_blog_posts_slug ON blog_posts(slug);
CREATE INDEX IF NOT EXISTS idx_blog_posts_status ON blog_posts(status);
CREATE INDEX IF NOT EXISTS idx_blog_posts_category ON blog_posts(category_id);
CREATE INDEX IF NOT EXISTS idx_blog_posts_tags ON blog_posts USING GIN(tags);
CREATE INDEX IF NOT EXISTS idx_blog_posts_health_issues ON blog_posts USING GIN(health_issue_ids);
CREATE INDEX IF NOT EXISTS idx_blog_posts_symptoms ON blog_posts USING GIN(symptom_ids);

-- ============================================
-- TRIGGER FOR UPDATED_AT
-- ============================================
CREATE TRIGGER update_blog_posts_updated_at
    BEFORE UPDATE ON blog_posts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- ROW LEVEL SECURITY (RLS)
-- ============================================
ALTER TABLE blog_posts ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Allow public read access to published blog_posts"
    ON blog_posts FOR SELECT
    USING (status = 'published' AND visibility = 'public');

CREATE POLICY "Allow service role full access to blog_posts"
    ON blog_posts FOR ALL
    USING (auth.role() = 'service_role');

-- ============================================
-- GRANTS
-- ============================================
GRANT SELECT ON blog_posts TO anon, authenticated;
GRANT ALL ON blog_posts TO service_role;
