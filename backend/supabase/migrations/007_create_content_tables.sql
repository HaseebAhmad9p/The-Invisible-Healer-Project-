-- ============================================
-- Migration 007: Create Content & Professionals Tables
-- The Invisible Healer - Videos, Doctors, Consultations
-- ============================================

-- ============================================
-- VIDEOS TABLE
-- Informative health videos with transcripts
-- ============================================
CREATE TABLE IF NOT EXISTS videos (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    description TEXT,

    -- Video source configuration
    source_type TEXT NOT NULL CHECK (source_type IN ('youtube', 'vimeo', 'self_hosted')),
    source_url TEXT NOT NULL,
    embed_url TEXT,
    thumbnail_url TEXT,
    duration_seconds INTEGER,

    -- Transcript for accessibility and search
    transcript_text TEXT,

    -- Status
    status TEXT DEFAULT 'draft' CHECK (status IN ('draft', 'published', 'archived')),

    -- Linking to existing entities
    category_id TEXT REFERENCES categories(id),
    health_issue_ids TEXT[] DEFAULT '{}',
    symptom_ids TEXT[] DEFAULT '{}',

    -- Metadata
    tags TEXT[] DEFAULT '{}',

    -- Sources/Citations
    sources JSONB DEFAULT '[]',

    -- Required medical disclaimer
    medical_disclaimer TEXT NOT NULL DEFAULT 'This video is for educational purposes only and is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition.',

    -- Authorship
    created_by_user_id TEXT,

    -- Versioning
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Videos indexes
CREATE UNIQUE INDEX IF NOT EXISTS idx_videos_slug ON videos(slug);
CREATE INDEX IF NOT EXISTS idx_videos_status ON videos(status);
CREATE INDEX IF NOT EXISTS idx_videos_category ON videos(category_id);
CREATE INDEX IF NOT EXISTS idx_videos_source_type ON videos(source_type);
CREATE INDEX IF NOT EXISTS idx_videos_tags ON videos USING GIN(tags);
CREATE INDEX IF NOT EXISTS idx_videos_health_issues ON videos USING GIN(health_issue_ids);

-- ============================================
-- DOCTORS TABLE
-- Healthcare professional profiles
-- ============================================
CREATE TABLE IF NOT EXISTS doctors (
    id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    display_name TEXT,
    photo_url TEXT,

    -- Professional info
    credentials TEXT,
    bio TEXT,

    -- Specializations (link to categories for body systems/medical areas)
    specialty_category_ids TEXT[] DEFAULT '{}',

    -- Conditions this doctor specializes in
    health_issue_ids TEXT[] DEFAULT '{}',

    -- Languages and location
    languages TEXT[] DEFAULT '{}',
    country TEXT,
    city TEXT,

    -- Consultation settings
    consultation_modes TEXT[] DEFAULT '{}',  -- e.g., ['online', 'in_person']
    consultation_fee_note TEXT,
    booking_url TEXT,

    -- License information
    license_number TEXT,
    license_region TEXT,
    years_experience INTEGER,

    -- Status and ordering
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    is_featured BOOLEAN DEFAULT FALSE,
    sort_order INTEGER DEFAULT 0,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Doctors indexes
CREATE INDEX IF NOT EXISTS idx_doctors_status ON doctors(status);
CREATE INDEX IF NOT EXISTS idx_doctors_is_featured ON doctors(is_featured);
CREATE INDEX IF NOT EXISTS idx_doctors_specialty_categories ON doctors USING GIN(specialty_category_ids);
CREATE INDEX IF NOT EXISTS idx_doctors_health_issues ON doctors USING GIN(health_issue_ids);
CREATE INDEX IF NOT EXISTS idx_doctors_sort_order ON doctors(sort_order);

-- ============================================
-- CONSULTATION REQUESTS TABLE
-- User booking requests (supports anonymity)
-- ============================================
CREATE TABLE IF NOT EXISTS consultation_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Human-friendly public ID for reference
    public_request_id TEXT UNIQUE NOT NULL,

    -- Status workflow
    status TEXT DEFAULT 'new' CHECK (status IN ('new', 'triaged', 'scheduled', 'closed', 'spam')),

    -- Contact information (all nullable for anonymity)
    preferred_contact_method TEXT CHECK (preferred_contact_method IN ('email', 'phone', 'whatsapp', 'none')),
    name TEXT,
    email TEXT,
    phone TEXT,

    -- Scheduling
    timezone TEXT,
    preferred_datetime TIMESTAMPTZ,

    -- Request details
    notes TEXT,

    -- Linking to existing entities
    category_id TEXT REFERENCES categories(id),
    health_issue_id TEXT REFERENCES health_issues(id),
    symptom_ids TEXT[] DEFAULT '{}',
    doctor_id TEXT REFERENCES doctors(id),

    -- Privacy consent
    consent_to_store_data BOOLEAN DEFAULT FALSE,

    -- Admin-only notes
    internal_notes TEXT,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Consultation requests indexes
CREATE UNIQUE INDEX IF NOT EXISTS idx_consultation_requests_public_id ON consultation_requests(public_request_id);
CREATE INDEX IF NOT EXISTS idx_consultation_requests_status ON consultation_requests(status);
CREATE INDEX IF NOT EXISTS idx_consultation_requests_doctor ON consultation_requests(doctor_id);
CREATE INDEX IF NOT EXISTS idx_consultation_requests_created_at ON consultation_requests(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_consultation_requests_health_issue ON consultation_requests(health_issue_id);

-- ============================================
-- ANONYMOUS SUBMISSIONS TABLE (Optional)
-- Community stories/feedback without identifiers
-- ============================================
CREATE TABLE IF NOT EXISTS anonymous_submissions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Submission type
    type TEXT NOT NULL CHECK (type IN ('story', 'feedback', 'correction')),

    -- Content
    content TEXT NOT NULL,

    -- Optional linking
    related_health_issue_ids TEXT[] DEFAULT '{}',
    related_symptom_ids TEXT[] DEFAULT '{}',

    -- Optional contact (user's choice)
    contact_email TEXT,

    -- Consent and status
    consent BOOLEAN DEFAULT FALSE,
    status TEXT DEFAULT 'new' CHECK (status IN ('new', 'reviewed', 'approved', 'rejected')),

    -- Admin notes
    admin_notes TEXT,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Anonymous submissions indexes
CREATE INDEX IF NOT EXISTS idx_anonymous_submissions_type ON anonymous_submissions(type);
CREATE INDEX IF NOT EXISTS idx_anonymous_submissions_status ON anonymous_submissions(status);

-- ============================================
-- TRIGGERS FOR UPDATED_AT
-- ============================================

-- Videos trigger
CREATE TRIGGER update_videos_updated_at
    BEFORE UPDATE ON videos
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Doctors trigger
CREATE TRIGGER update_doctors_updated_at
    BEFORE UPDATE ON doctors
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Consultation requests trigger
CREATE TRIGGER update_consultation_requests_updated_at
    BEFORE UPDATE ON consultation_requests
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Anonymous submissions trigger
CREATE TRIGGER update_anonymous_submissions_updated_at
    BEFORE UPDATE ON anonymous_submissions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- ROW LEVEL SECURITY (RLS)
-- ============================================

-- Enable RLS on all new tables
ALTER TABLE videos ENABLE ROW LEVEL SECURITY;
ALTER TABLE doctors ENABLE ROW LEVEL SECURITY;
ALTER TABLE consultation_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE anonymous_submissions ENABLE ROW LEVEL SECURITY;

-- Videos policies
CREATE POLICY "Allow public read access to published videos"
    ON videos FOR SELECT
    USING (status = 'published');

CREATE POLICY "Allow service role full access to videos"
    ON videos FOR ALL
    USING (auth.role() = 'service_role');

-- Doctors policies
CREATE POLICY "Allow public read access to active doctors"
    ON doctors FOR SELECT
    USING (status = 'active');

CREATE POLICY "Allow service role full access to doctors"
    ON doctors FOR ALL
    USING (auth.role() = 'service_role');

-- Consultation requests policies (private - admin only)
CREATE POLICY "Allow service role full access to consultation_requests"
    ON consultation_requests FOR ALL
    USING (auth.role() = 'service_role');

-- Allow public insert for future website/chatbot integration
CREATE POLICY "Allow public insert to consultation_requests"
    ON consultation_requests FOR INSERT
    WITH CHECK (true);

-- Anonymous submissions policies
CREATE POLICY "Allow public insert to anonymous_submissions"
    ON anonymous_submissions FOR INSERT
    WITH CHECK (true);

CREATE POLICY "Allow service role full access to anonymous_submissions"
    ON anonymous_submissions FOR ALL
    USING (auth.role() = 'service_role');

-- ============================================
-- GRANTS
-- ============================================

-- Videos: public read published, admin full
GRANT SELECT ON videos TO anon, authenticated;
GRANT ALL ON videos TO service_role;

-- Doctors: public read active, admin full
GRANT SELECT ON doctors TO anon, authenticated;
GRANT ALL ON doctors TO service_role;

-- Consultation requests: admin only (except insert)
GRANT INSERT ON consultation_requests TO anon, authenticated;
GRANT ALL ON consultation_requests TO service_role;

-- Anonymous submissions: public insert, admin full
GRANT INSERT ON anonymous_submissions TO anon, authenticated;
GRANT ALL ON anonymous_submissions TO service_role;

-- ============================================
-- HELPER FUNCTION: Generate public request ID
-- ============================================
CREATE OR REPLACE FUNCTION generate_public_request_id()
RETURNS TEXT AS $$
DECLARE
    chars TEXT := 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    result TEXT := 'CONS-';
    i INTEGER;
BEGIN
    FOR i IN 1..6 LOOP
        result := result || substr(chars, floor(random() * length(chars) + 1)::integer, 1);
    END LOOP;
    RETURN result;
END;
$$ LANGUAGE plpgsql;

-- Trigger to auto-generate public_request_id
CREATE OR REPLACE FUNCTION set_public_request_id()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.public_request_id IS NULL OR NEW.public_request_id = '' THEN
        LOOP
            NEW.public_request_id := generate_public_request_id();
            EXIT WHEN NOT EXISTS (
                SELECT 1 FROM consultation_requests
                WHERE public_request_id = NEW.public_request_id
            );
        END LOOP;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_set_public_request_id
    BEFORE INSERT ON consultation_requests
    FOR EACH ROW
    EXECUTE FUNCTION set_public_request_id();
