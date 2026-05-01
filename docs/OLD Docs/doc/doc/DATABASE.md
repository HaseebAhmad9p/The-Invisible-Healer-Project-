# Database Schema Documentation

The Invisible Healer uses PostgreSQL via Supabase with Row Level Security (RLS) policies.

## Overview

The database is organized into several domains:

1. **Core Health Data**: Categories, Symptoms, Health Issues, Products, Remedies, Red Flags
2. **Food & Nutrition**: Foods, Food Categories, Health Issue-Food Links
3. **Content & Media**: Blog Posts, Videos
4. **Professionals**: Doctors, Consultation Requests
5. **Chat System**: Chat Sessions, Chat Messages, LLM Cache
6. **Link Tables**: Disease-Symptoms, Food-Symptoms

## Entity Relationship Diagram

```
                            ┌─────────────┐
                            │ categories  │
                            └──────┬──────┘
                                   │
       ┌───────────────┬───────────┼───────────────┬───────────────┐
       │               │           │               │               │
       ▼               ▼           ▼               ▼               ▼
┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
│  symptoms   │ │health_issues│ │  products   │ │  remedies   │ │  red_flags  │
└──────┬──────┘ └──────┬──────┘ └─────────────┘ └─────────────┘ └─────────────┘
       │               │
       │        ┌──────┴──────┐
       │        │             │
       ▼        ▼             ▼
┌─────────────────────┐  ┌─────────────────────┐
│  disease_symptoms   │  │ health_issue_foods  │
│   (link table)      │  │   (link table)      │
└─────────────────────┘  └─────────────────────┘


┌─────────────────┐       ┌─────────────────┐
│ food_categories │◄──────│     foods       │
└─────────────────┘       └────────┬────────┘
                                   │
                                   ▼
                          ┌─────────────────┐
                          │  food_symptoms  │
                          │  (link table)   │
                          └─────────────────┘


┌─────────────────┐       ┌─────────────────┐
│   blog_posts    │       │     videos      │
└─────────────────┘       └─────────────────┘


┌─────────────────┐       ┌──────────────────────┐
│    doctors      │◄──────│ consultation_requests │
└─────────────────┘       └──────────────────────┘


┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│ chat_sessions   │◄──────│ chat_messages   │       │   llm_cache     │
└─────────────────┘       └─────────────────┘       └─────────────────┘
```

---

## Core Tables

### categories

Central categorization table used by multiple entities.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `cat_respiratory`) |
| name | TEXT | NOT NULL | Display name |
| description | TEXT | | Optional description |
| status | TEXT | CHECK | `active` or `deprecated` |
| version | INTEGER | DEFAULT 1 | Version number |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

### symptoms

Health symptoms with embedded questions for assessment.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `sym_headache`) |
| name | TEXT | NOT NULL | Symptom name |
| overview | TEXT | NOT NULL | Description of the symptom |
| category_id | TEXT | FK → categories | Related category |
| patient_phrases | TEXT[] | DEFAULT '{}' | Common phrases patients use |
| synonyms | TEXT[] | DEFAULT '{}' | Medical/alternative names |
| baseline_priority | INTEGER | | Default priority for sorting |
| questions | JSONB | DEFAULT '[]' | Embedded assessment questions |
| version | INTEGER | DEFAULT 1 | Version number |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**Questions JSONB Structure:**
```json
[
  {
    "id": "q1",
    "text": "How severe is your headache?",
    "type": "scale_1_10",
    "options": [],
    "help_text": "1 is barely noticeable, 10 is unbearable",
    "units": null,
    "required": true,
    "order": 1,
    "signals": {
      "red_flag_boost": null,
      "severity_modifier": 0.1,
      "confidence_factor": null
    }
  }
]
```

### health_issues

Health conditions/diseases with symptom mappings.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `hi_migraine`) |
| name | TEXT | NOT NULL | Condition name |
| category_id | TEXT | FK → categories | Related category |
| overview | TEXT | NOT NULL | Description |
| aliases | TEXT[] | DEFAULT '{}' | Alternative names |
| severity_class | TEXT | CHECK | `mild`, `moderate`, `severe`, `critical` |
| red_flag_ids | TEXT[] | DEFAULT '{}' | Associated red flags |
| baseline_product_ids | TEXT[] | DEFAULT '{}' | Recommended products |
| baseline_remedy_ids | TEXT[] | DEFAULT '{}' | Recommended remedies |
| status | TEXT | CHECK | `draft`, `published`, `deprecated` |
| version | INTEGER | DEFAULT 1 | Version number |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

### products

Health products (OTC medications, supplements).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `prod_ibuprofen`) |
| name | TEXT | NOT NULL | Product name |
| category_id | TEXT | FK → categories | Related category |
| brand | TEXT | | Brand name |
| npn | TEXT | | Natural Product Number (Canada) |
| formulation | JSONB | DEFAULT '[]' | Ingredients and amounts |
| warnings | TEXT[] | DEFAULT '{}' | Safety warnings |
| recommended_dosage | TEXT | | Dosage instructions |
| duration_of_use | TEXT | | Usage duration guidance |
| directions | TEXT | | How to take/use |
| flags | JSONB | DEFAULT {...} | Educational/rx flags |
| linked_symptoms | JSONB | DEFAULT '[]' | Symptom links with priority |
| version | INTEGER | DEFAULT 1 | Version number |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**Linked Symptoms JSONB Structure:**
```json
[
  {
    "symptom_id": "sym_headache",
    "priority": 1,
    "notes": "First-line treatment"
  }
]
```

### remedies

Home remedies and non-pharmaceutical treatments.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `rem_cold_compress`) |
| name | TEXT | NOT NULL | Remedy name |
| category_id | TEXT | FK → categories | Related category |
| action_type | TEXT | CHECK, NOT NULL | `oral`, `topical`, `rest`, `hydration`, `diet`, `exercise`, `monitoring`, `breathing`, `other` |
| instructions | TEXT | NOT NULL | How to apply/use |
| dosage_amount | TEXT | | Amount/duration |
| duration | TEXT | | How long to use |
| warnings | TEXT[] | DEFAULT '{}' | Safety warnings |
| linked_symptoms | JSONB | DEFAULT '[]' | Symptom links with priority |
| version | INTEGER | DEFAULT 1 | Version number |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

### red_flags

Medical warning signs requiring professional attention.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `rf_chest_pain`) |
| name | TEXT | NOT NULL | Red flag name |
| category_id | TEXT | FK → categories | Related category |
| urgency | TEXT | CHECK, NOT NULL | `urgent`, `emergency`, `clinician_soon` |
| message | TEXT | NOT NULL | Warning message to display |
| triggers | JSONB | DEFAULT '[]' | Trigger conditions |
| linked_symptoms | JSONB | DEFAULT '[]' | Symptom links |
| version | INTEGER | DEFAULT 1 | Version number |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

---

## Link Tables

### disease_symptoms

Links health issues to symptoms with weights.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Auto-generated UUID |
| disease_id | TEXT | FK → health_issues, NOT NULL | Health issue reference |
| symptom_id | TEXT | FK → symptoms, NOT NULL | Symptom reference |
| weight | DECIMAL(3,2) | CHECK 0-1, DEFAULT 0.5 | Relevance weight |
| is_hallmark | BOOLEAN | DEFAULT FALSE | Is this a defining symptom? |
| typical | TEXT | CHECK | `common` or `less_common` |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**Unique Constraint:** `(disease_id, symptom_id)`

---

## Food & Nutrition Tables

### food_categories

Categories for organizing foods.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `fcat_vegetables`) |
| name | TEXT | NOT NULL | Category name |
| description | TEXT | | Description |
| icon | TEXT | | Icon identifier |
| display_order | INTEGER | DEFAULT 0 | Sort order |
| status | TEXT | CHECK | `active` or `deprecated` |
| version | INTEGER | DEFAULT 1 | Version number |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

### foods

Food items with nutritional context.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `food_ginger`) |
| name | TEXT | NOT NULL | Food name |
| category_id | TEXT | FK → food_categories | Food category |
| overview | TEXT | NOT NULL | Description |
| benefits | TEXT[] | DEFAULT '{}' | Health benefits |
| risks | TEXT[] | DEFAULT '{}' | Potential risks |
| nutritional_context | JSONB | DEFAULT '{}' | Nutritional properties |
| preparation_tips | TEXT | | How to prepare |
| serving_suggestions | TEXT | | Serving ideas |
| tags | TEXT[] | DEFAULT '{}' | Search tags |
| aliases | TEXT[] | DEFAULT '{}' | Alternative names |
| image_url | TEXT | | Image URL |
| status | TEXT | CHECK | `draft`, `published`, `deprecated` |
| version | INTEGER | DEFAULT 1 | Version number |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**Nutritional Context JSONB Structure:**
```json
{
  "high_sugar": false,
  "low_sugar": true,
  "inflammatory": false,
  "anti_inflammatory": true,
  "cooling": true,
  "heating": false,
  "high_fiber": true,
  "probiotic": false
}
```

### food_symptoms

Links foods to symptoms they help or worsen.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Auto-generated UUID |
| food_id | TEXT | FK → foods, NOT NULL | Food reference |
| symptom_id | TEXT | FK → symptoms, NOT NULL | Symptom reference |
| relationship_type | TEXT | CHECK, NOT NULL | `helps` or `worsens` |
| priority | INTEGER | DEFAULT 5 | Relevance (1-10) |
| reason | TEXT | | Explanation |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

### health_issue_foods

Links foods to health issues with recommendations.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Auto-generated UUID |
| health_issue_id | TEXT | FK → health_issues, NOT NULL | Health issue reference |
| food_id | TEXT | FK → foods, NOT NULL | Food reference |
| relationship_type | TEXT | CHECK, NOT NULL | `include` or `avoid` |
| priority | INTEGER | DEFAULT 5 | Relevance (1-10) |
| reason | TEXT | | Explanation |
| notes | TEXT | | Additional notes |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

---

## Content & Media Tables

### blog_posts

Health education articles.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `blog_migraines`) |
| title | TEXT | NOT NULL | Article title |
| slug | TEXT | UNIQUE, NOT NULL | URL-friendly slug |
| excerpt | TEXT | | Short summary |
| content_md | TEXT | NOT NULL | Markdown content |
| cover_image_url | TEXT | | Cover image URL |
| status | TEXT | CHECK | `draft`, `published`, `archived` |
| visibility | TEXT | CHECK | `public` or `unlisted` |
| category_id | TEXT | FK → categories | Related category |
| health_issue_ids | TEXT[] | DEFAULT '{}' | Linked health issues |
| symptom_ids | TEXT[] | DEFAULT '{}' | Linked symptoms |
| food_ids | TEXT[] | DEFAULT '{}' | Linked foods |
| product_ids | TEXT[] | DEFAULT '{}' | Linked products |
| remedy_ids | TEXT[] | DEFAULT '{}' | Linked remedies |
| tags | TEXT[] | DEFAULT '{}' | Search tags |
| reading_time_minutes | INTEGER | | Estimated read time |
| seo_title | TEXT | | SEO meta title |
| seo_description | TEXT | | SEO meta description |
| sources | JSONB | DEFAULT '[]' | Citations |
| medical_disclaimer | TEXT | NOT NULL | Required disclaimer |
| author_user_id | TEXT | | Author reference |
| version | INTEGER | DEFAULT 1 | Version number |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

### videos

Health education videos.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `vid_migraine_tips`) |
| title | TEXT | NOT NULL | Video title |
| slug | TEXT | UNIQUE, NOT NULL | URL-friendly slug |
| description | TEXT | | Description |
| source_type | TEXT | CHECK, NOT NULL | `youtube`, `vimeo`, `self_hosted` |
| source_url | TEXT | NOT NULL | Original video URL |
| embed_url | TEXT | | Embed URL |
| thumbnail_url | TEXT | | Thumbnail image URL |
| duration_seconds | INTEGER | | Video length |
| transcript_text | TEXT | | Full transcript |
| status | TEXT | CHECK | `draft`, `published`, `archived` |
| category_id | TEXT | FK → categories | Related category |
| health_issue_ids | TEXT[] | DEFAULT '{}' | Linked health issues |
| symptom_ids | TEXT[] | DEFAULT '{}' | Linked symptoms |
| tags | TEXT[] | DEFAULT '{}' | Search tags |
| sources | JSONB | DEFAULT '[]' | Citations |
| medical_disclaimer | TEXT | NOT NULL | Required disclaimer |
| created_by_user_id | TEXT | | Creator reference |
| version | INTEGER | DEFAULT 1 | Version number |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

---

## Professional Tables

### doctors

Healthcare professional profiles.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | TEXT | PRIMARY KEY | Unique identifier (e.g., `doc_smith`) |
| full_name | TEXT | NOT NULL | Full legal name |
| display_name | TEXT | | Display name |
| photo_url | TEXT | | Profile photo URL |
| credentials | TEXT | | Degrees/certifications |
| bio | TEXT | | Biography |
| specialty_category_ids | TEXT[] | DEFAULT '{}' | Specialty categories |
| health_issue_ids | TEXT[] | DEFAULT '{}' | Conditions treated |
| languages | TEXT[] | DEFAULT '{}' | Languages spoken |
| country | TEXT | | Country |
| city | TEXT | | City |
| consultation_modes | TEXT[] | DEFAULT '{}' | `online`, `in_person` |
| consultation_fee_note | TEXT | | Fee information |
| booking_url | TEXT | | Booking link |
| license_number | TEXT | | License number |
| license_region | TEXT | | Licensing jurisdiction |
| years_experience | INTEGER | | Years of experience |
| status | TEXT | CHECK | `active` or `inactive` |
| is_featured | BOOLEAN | DEFAULT FALSE | Featured on homepage |
| sort_order | INTEGER | DEFAULT 0 | Display order |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

### consultation_requests

User booking/contact requests.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Auto-generated UUID |
| public_request_id | TEXT | UNIQUE, NOT NULL | Human-friendly ID (e.g., `CONS-8F2K9Q`) |
| status | TEXT | CHECK | `new`, `triaged`, `scheduled`, `closed`, `spam` |
| preferred_contact_method | TEXT | CHECK | `email`, `phone`, `whatsapp`, `none` |
| name | TEXT | | Contact name (optional) |
| email | TEXT | | Contact email (optional) |
| phone | TEXT | | Contact phone (optional) |
| timezone | TEXT | | User's timezone |
| preferred_datetime | TIMESTAMPTZ | | Preferred appointment time |
| notes | TEXT | | User's notes |
| category_id | TEXT | FK → categories | Related category |
| health_issue_id | TEXT | FK → health_issues | Related condition |
| symptom_ids | TEXT[] | DEFAULT '{}' | Reported symptoms |
| doctor_id | TEXT | FK → doctors | Requested/assigned doctor |
| consent_to_store_data | BOOLEAN | DEFAULT FALSE | Privacy consent |
| internal_notes | TEXT | | Admin-only notes |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**Public Request ID Generation:**
Auto-generated via trigger using format `CONS-XXXXXX` (6 alphanumeric characters).

---

## Chat System Tables

### chat_sessions

Active chat sessions.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Auto-generated UUID |
| session_id | TEXT | UNIQUE, NOT NULL | Client session identifier |
| case_type | INTEGER | CHECK | 1 or 2 |
| phase | TEXT | DEFAULT 'initial' | Current flow phase |
| health_issue_id | TEXT | FK → health_issues | Identified condition |
| disease_id | TEXT | | Legacy disease reference |
| symptoms_to_check | TEXT[] | DEFAULT '{}' | Pending symptoms |
| confirmed_symptoms | TEXT[] | DEFAULT '{}' | Confirmed symptoms |
| current_symptom_index | INTEGER | DEFAULT 0 | Progress tracking |
| current_question_index | INTEGER | DEFAULT 0 | Question progress |
| asked_questions | TEXT[] | DEFAULT '{}' | Asked question IDs |
| answers | JSONB | DEFAULT '{}' | User answers |
| adaptive_mode | BOOLEAN | DEFAULT FALSE | Adaptive questioning |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

### chat_messages

Individual chat messages.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Auto-generated UUID |
| session_id | TEXT | NOT NULL | Session reference |
| role | TEXT | CHECK, NOT NULL | `user`, `assistant`, `system` |
| content | TEXT | NOT NULL | Message content |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

### llm_cache

LLM response cache for performance.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Auto-generated UUID |
| cache_key | TEXT | UNIQUE, NOT NULL | Cache lookup key |
| cache_type | TEXT | NOT NULL | Type of cached content |
| response | TEXT | NOT NULL | Cached response |
| health_issue_name | TEXT | | Associated health issue |
| symptom_name | TEXT | | Associated symptom |
| hit_count | INTEGER | DEFAULT 0 | Usage counter |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |
| expires_at | TIMESTAMPTZ | | Expiration time |

---

## Indexes

Key indexes for query performance:

```sql
-- Categories
CREATE INDEX idx_categories_status ON categories(status);

-- Symptoms
CREATE INDEX idx_symptoms_category ON symptoms(category_id);
CREATE INDEX idx_symptoms_phrases ON symptoms USING GIN(patient_phrases);

-- Health Issues
CREATE INDEX idx_health_issues_category ON health_issues(category_id);
CREATE INDEX idx_health_issues_status ON health_issues(status);

-- Products/Remedies
CREATE INDEX idx_products_category ON products(category_id);
CREATE INDEX idx_remedies_category ON remedies(category_id);

-- Disease-Symptoms
CREATE INDEX idx_disease_symptoms_disease ON disease_symptoms(disease_id);
CREATE INDEX idx_disease_symptoms_symptom ON disease_symptoms(symptom_id);

-- Foods
CREATE INDEX idx_foods_category ON foods(category_id);
CREATE INDEX idx_foods_tags ON foods USING GIN(tags);

-- Blog Posts
CREATE UNIQUE INDEX idx_blog_posts_slug ON blog_posts(slug);
CREATE INDEX idx_blog_posts_status ON blog_posts(status);
CREATE INDEX idx_blog_posts_tags ON blog_posts USING GIN(tags);

-- Videos
CREATE UNIQUE INDEX idx_videos_slug ON videos(slug);
CREATE INDEX idx_videos_status ON videos(status);

-- Doctors
CREATE INDEX idx_doctors_status ON doctors(status);
CREATE INDEX idx_doctors_is_featured ON doctors(is_featured);

-- Consultations
CREATE INDEX idx_consultation_requests_status ON consultation_requests(status);
CREATE INDEX idx_consultation_requests_created_at ON consultation_requests(created_at DESC);

-- Chat
CREATE INDEX idx_chat_messages_session ON chat_messages(session_id);
CREATE INDEX idx_llm_cache_key ON llm_cache(cache_key);
```

---

## Row Level Security (RLS)

All tables have RLS enabled with policies:

### Public Read Access
- `categories`, `symptoms`, `health_issues`: Full public read
- `blog_posts`: Public read where `status = 'published'`
- `videos`: Public read where `status = 'published'`
- `doctors`: Public read where `status = 'active'`

### Admin/Service Role
- All tables grant full access to `service_role`
- Used by backend API with service key

### Public Write Access
- `consultation_requests`: Public INSERT (for booking forms)
- `anonymous_submissions`: Public INSERT

---

## Triggers

Auto-update `updated_at` on all tables:

```sql
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_[table]_updated_at
    BEFORE UPDATE ON [table]
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
```

---

## Migration Files

| File | Description |
|------|-------------|
| 001_create_tables.sql | Core tables (categories, symptoms, health_issues, products, remedies, red_flags, chat) |
| 002_create_indexes.sql | Performance indexes |
| 003_create_triggers.sql | Auto-update triggers |
| 004_setup_rls.sql | Row Level Security policies |
| 005_grant_permissions.sql | Role permissions |
| 006_create_foods_tables.sql | Foods, food categories, food links |
| 007_create_content_tables.sql | Blog posts, videos, doctors, consultations |
