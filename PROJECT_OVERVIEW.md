# The Invisible Healer - Complete Project Documentation

> A comprehensive developer pitch document covering every microscopic detail of the project.

**Last Updated:** January 18, 2026
**Project Status:** Active Development (Test Branch)
**Version:** 1.0.0

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Project Purpose & Vision](#project-purpose--vision)
3. [Technology Stack](#technology-stack)
4. [Architecture Overview](#architecture-overview)
5. [Directory Structure](#directory-structure)
6. [Backend Deep Dive](#backend-deep-dive)
7. [Database Schema](#database-schema)
8. [API Endpoints](#api-endpoints)
9. [Frontend Applications](#frontend-applications)
10. [Chat System & AI Integration](#chat-system--ai-integration)
11. [Authentication & Security](#authentication--security)
12. [Features Implemented](#features-implemented)
13. [Features In Progress](#features-in-progress)
14. [Known Issues & Technical Debt](#known-issues--technical-debt)
15. [Setup & Development](#setup--development)
16. [Deployment Configuration](#deployment-configuration)
17. [Third-Party Integrations](#third-party-integrations)

---

## Executive Summary

**The Invisible Healer** is an AI-powered health chatbot system designed to help users understand their symptoms and receive personalized recommendations. The project consists of:

- **Public Chatbot** - A conversational AI interface where users describe symptoms and receive guidance
- **Admin Panel** - A content management system for medical professionals to manage health data
- **Shared Backend** - A FastAPI server handling both chatbot AI and admin operations

The system uses a knowledge base of diseases, symptoms, remedies, products, and foods to provide contextual health information - all managed through the admin panel and served by the chatbot.

---

## Project Purpose & Vision

### Core Objectives

1. **Symptom Assessment** - Guide users through symptom identification using natural conversation
2. **Health Education** - Provide educational information about health conditions (not diagnosis)
3. **Personalized Recommendations** - Suggest remedies, products, and foods based on symptoms
4. **Content Management** - Enable medical professionals to maintain the health knowledge base

### What It Is NOT

- **NOT a diagnostic tool** - The system explicitly disclaims medical diagnosis
- **NOT a replacement for doctors** - Always recommends consulting healthcare providers
- **NOT generating medical content** - AI only rephrases database content, never invents information

---

## Technology Stack

### Backend
| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.14+ | Core language |
| FastAPI | >=0.128.0 | REST API framework |
| Uvicorn | >=0.40.0 | ASGI server |
| Pydantic | >=2.12.0 | Data validation |
| Supabase | >=2.27.0 | Database client |
| OpenAI | >=2.14.0 | LLM integration |
| slowapi | >=0.1.9 | Rate limiting |
| cachetools | >=6.2.0 | In-memory caching |
| httpx | >=0.28.0 | HTTP client |

### Frontend (Both Apps)
| Technology | Version | Purpose |
|------------|---------|---------|
| React | 18.3.1 | UI framework |
| TypeScript | 5.8.3 | Type safety |
| Vite | 5.4.19 | Build tool |
| TailwindCSS | 3.4.17 | Styling |
| React Router | 6.30.1 | Navigation |
| React Query | 5.83.0 | Data fetching |
| Radix UI | Various | Accessible components |
| Recharts | 2.15.4 | Charts (Dashboard) |
| Zod | 3.25.76 | Schema validation |
| React Hook Form | 7.61.1 | Form handling |
| Lucide React | 0.462.0 | Icons |
| Sonner | 1.7.4 | Toast notifications |

### Admin-Specific
| Technology | Version | Purpose |
|------------|---------|---------|
| Supabase JS | 2.90.1 | Auth & storage client |

### Database & Infrastructure
| Service | Purpose |
|---------|---------|
| Supabase | PostgreSQL database, Auth, Storage |
| OpenAI GPT-4o-mini | Natural language processing |

---

## Architecture Overview

```
                    +----------------------------------+
                    |           DNS/Hostinger          |
                    +----------------------------------+
                              |
        +---------------------+---------------------+
        |                     |                     |
        v                     v                     v
+---------------+    +---------------+    +------------------+
|   Chatbot     |    |    Admin      |    |     Backend      |
|   Frontend    |    |   Frontend    |    |     API          |
|   (Vercel)    |    |   (Vercel)    |    |   (Railway)      |
+---------------+    +---------------+    +------------------+
        |                     |                     |
        |      HTTPS API Calls (JWT Auth)           |
        +---------------------+---------------------+
                              |
                              v
                    +------------------+
                    |    Supabase      |
                    |  - PostgreSQL    |
                    |  - Auth (JWT)    |
                    |  - Storage       |
                    +------------------+
                              |
                              v
                    +------------------+
                    |   OpenAI API     |
                    |  (GPT-4o-mini)   |
                    +------------------+
```

### Key Architecture Decisions

1. **Monorepo with Separate Deployments** - Shared codebase but independent deployments for security
2. **Backend Serves Both Frontends** - Single API with route-based access control
3. **Supabase for Everything** - Database, Auth, and Storage in one platform
4. **LLM for Rephrasing Only** - AI doesn't generate medical content, only natural language

---

## Directory Structure

```
The-Invisible-Healer-Project/
├── backend/                          # Python FastAPI backend
│   ├── app/
│   │   ├── main.py                  # FastAPI entry point
│   │   ├── __init__.py
│   │   │
│   │   ├── api/v1/                  # Public chatbot API
│   │   │   ├── __init__.py
│   │   │   ├── chat.py              # Chat message endpoint
│   │   │   └── chat_history.py      # Chat history endpoints
│   │   │
│   │   ├── admin/                   # Admin panel API
│   │   │   ├── __init__.py
│   │   │   ├── router.py            # Main admin router
│   │   │   ├── base.py              # Base CRUD operations
│   │   │   ├── utils.py             # ID generators, helpers
│   │   │   └── routes/              # Entity-specific routes
│   │   │       ├── __init__.py
│   │   │       ├── health_issues.py
│   │   │       ├── symptoms.py
│   │   │       ├── categories.py
│   │   │       ├── remedies.py
│   │   │       ├── products.py
│   │   │       ├── red_flags.py
│   │   │       ├── foods.py
│   │   │       ├── food_categories.py
│   │   │       ├── uploads.py       # File upload handling
│   │   │       ├── links.py         # Disease-symptom links
│   │   │       └── lookups.py       # Dropdown data
│   │   │
│   │   ├── core/                    # Core configurations
│   │   │   ├── __init__.py
│   │   │   ├── config.py            # Pydantic settings
│   │   │   ├── database.py          # Supabase client
│   │   │   ├── rate_limit.py        # slowapi configuration
│   │   │   └── llm_rules.py         # LLM behavior rules
│   │   │
│   │   ├── services/                # Business logic
│   │   │   ├── __init__.py
│   │   │   ├── llm_service.py       # OpenAI integration
│   │   │   │
│   │   │   ├── chat/                # Chat flow services
│   │   │   │   ├── __init__.py
│   │   │   │   ├── session_manager.py
│   │   │   │   ├── health_issue_service.py
│   │   │   │   ├── symptom_service.py
│   │   │   │   ├── recommendation_service.py
│   │   │   │   └── case1_handler.py
│   │   │   │
│   │   │   ├── storage/             # Database operations
│   │   │   │   ├── __init__.py
│   │   │   │   └── supabase_store.py
│   │   │   │
│   │   │   └── validators/          # Data validation
│   │   │       ├── __init__.py
│   │   │       └── referential.py
│   │   │
│   │   └── schemas/                 # Pydantic models
│   │       ├── __init__.py
│   │       ├── admin.py             # Admin API schemas
│   │       ├── chat.py              # Chat schemas
│   │       ├── chat_history.py
│   │       ├── category.py
│   │       ├── questionnaire.py
│   │       └── red_flag.py
│   │
│   ├── supabase/                    # Database management
│   │   ├── migrations/
│   │   │   ├── 001_create_tables.sql
│   │   │   ├── 002_create_indexes.sql
│   │   │   ├── 003_create_triggers.sql
│   │   │   ├── 004_setup_rls.sql
│   │   │   ├── 005_grant_permissions.sql
│   │   │   └── 006_create_foods_tables.sql
│   │   ├── dataseed.sql             # Production seed data
│   │   ├── seed_case1.sql           # Case 1 test data
│   │   └── seed_foods.sql           # Food database seed
│   │
│   ├── requirements.txt
│   ├── .env.example
│   └── .env                         # (gitignored)
│
├── chatbot-frontend/                # Public chatbot UI
│   ├── src/
│   │   ├── main.tsx
│   │   ├── app/                     # App routing
│   │   ├── pages/                   # Page components
│   │   ├── features/                # Feature modules
│   │   │   ├── chat/                # Chat messaging
│   │   │   ├── auth/                # Authentication
│   │   │   ├── history/             # Chat history
│   │   │   └── settings/            # User settings
│   │   ├── api/                     # API client
│   │   ├── layouts/                 # Layout components
│   │   ├── shared/                  # Shared components
│   │   ├── theme/                   # Theme config
│   │   └── styles/                  # Global styles
│   │
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.cjs
│   ├── tsconfig.json
│   └── .env.local                   # (gitignored)
│
├── admin-frontend/                  # Admin panel UI
│   ├── src/
│   │   ├── main.tsx
│   │   ├── app/
│   │   │   └── routes.tsx           # Admin routing
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx        # Overview dashboard
│   │   │   ├── NotFound.tsx
│   │   │   └── PlaceholderPage.tsx
│   │   ├── features/
│   │   │   ├── auth/                # Supabase auth
│   │   │   │   ├── components/
│   │   │   │   │   └── ProtectedRoute.tsx
│   │   │   │   ├── context/
│   │   │   │   │   └── AuthContext.tsx
│   │   │   │   └── pages/
│   │   │   │       └── LoginPage.tsx
│   │   │   │
│   │   │   └── admin/               # Content management
│   │   │       ├── api/
│   │   │       │   ├── adminApi.ts  # API methods
│   │   │       │   └── adminClient.ts
│   │   │       ├── pages/
│   │   │       │   ├── HealthIssuesPage.tsx
│   │   │       │   ├── SymptomsPage.tsx
│   │   │       │   ├── CategoriesPage.tsx
│   │   │       │   ├── RemediesPage.tsx
│   │   │       │   ├── ProductsPage.tsx
│   │   │       │   ├── RedFlagsPage.tsx
│   │   │       │   ├── FoodsPage.tsx
│   │   │       │   └── FoodCategoriesPage.tsx
│   │   │       ├── types.ts         # TypeScript types
│   │   │       ├── utils/
│   │   │       └── components/
│   │   │
│   │   ├── layouts/
│   │   │   ├── AdminLayout.tsx
│   │   │   └── AdminSidebar.tsx
│   │   ├── lib/
│   │   │   ├── utils.ts             # Utility functions
│   │   │   └── supabase.ts          # Supabase client
│   │   ├── shared/                  # Shared UI components
│   │   ├── theme/
│   │   └── styles/
│   │       └── global.css           # Design system
│   │
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.cjs
│   ├── tsconfig.json
│   └── .env.local                   # (gitignored)
│
├── docs/                            # Documentation
│   ├── MASTER-PROJECT-ANALYSIS.md
│   ├── README.md
│   ├── Progress/
│   ├── Suggestions/
│   └── problems/
│
├── .vscode/                         # VS Code settings
├── node_modules/                    # Root dependencies
├── package.json                     # Root scripts
├── package-lock.json
├── ARCHITECTURE.md
├── SETUP.md
├── .gitignore
└── PROJECT_OVERVIEW.md              # This file
```

---

## Backend Deep Dive

### FastAPI Application (`app/main.py`)

The main application configures:

1. **CORS Middleware** - Configurable origins (defaults for localhost development)
2. **Security Headers** - X-Content-Type-Options, X-Frame-Options, X-XSS-Protection, HSTS
3. **Rate Limiting** - slowapi with IP-based throttling
4. **Route Registration** - Chat API at `/api/v1`, Admin API at `/admin`

```python
# Key startup tasks:
@app.on_event("startup")
async def startup() -> None:
    # 1. Verify Supabase connection
    # 2. Pre-warm LLM cache with all health issues/symptoms
```

### Configuration (`app/core/config.py`)

Uses Pydantic Settings for environment variables:

```python
class Settings(BaseSettings):
    SUPABASE_URL: str
    SUPABASE_KEY: str  # Service role key (bypasses RLS)
    OPENAI_API_KEY: str
    APP_ENV: str = "development"
    ADMIN_ENABLED: bool = True  # Can disable admin in production
```

### Rate Limiting (`app/core/rate_limit.py`)

```python
CHAT_RATE_LIMIT = "20/minute"    # LLM calls are expensive
ADMIN_RATE_LIMIT = "60/minute"   # Higher for admin operations
DEFAULT_RATE_LIMIT = "100/minute"
```

### SupabaseStore (`app/services/storage/supabase_store.py`)

A singleton class handling all database operations:

```python
class SupabaseStore:
    # Entity CRUD
    def list_entities(self, entity_type: str) -> list[dict]
    def read_entity(self, entity_type: str, entity_id: str) -> dict | None
    def create_entity(self, entity_type: str, data: dict) -> dict
    def update_entity(self, entity_type: str, entity_id: str, data: dict) -> dict
    def delete_entity(self, entity_type: str, entity_id: str) -> bool

    # Link table operations
    def get_links_for_disease(self, disease_id: str) -> list[dict]
    def replace_disease_links(self, disease_id: str, links: list[dict]) -> list[dict]

    # Food-specific operations
    def get_foods_for_health_issue(self, health_issue_id: str) -> list[dict]
    def replace_health_issue_food_links(self, health_issue_id: str, links: list[dict])

    # File operations
    def upload_file(self, bucket: str, path: str, file: bytes, content_type: str) -> str
    def delete_file(self, bucket: str, path: str) -> bool

    # Retry mechanism for transient errors
    def _with_retry(func, max_retries=3, base_delay=0.5)
```

**Recent Fix:** Added exponential backoff retry for transient `httpx.ReadError` network errors.

---

## Database Schema

### Core Tables

#### categories
```sql
CREATE TABLE categories (
    id TEXT PRIMARY KEY,              -- e.g., "cat_herbal", "cat_otc"
    name TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'active',     -- 'active' | 'deprecated'
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### symptoms
```sql
CREATE TABLE symptoms (
    id TEXT PRIMARY KEY,              -- e.g., "sym_headache"
    name TEXT NOT NULL,
    overview TEXT NOT NULL,
    category_id TEXT REFERENCES categories(id),
    patient_phrases TEXT[] DEFAULT '{}',  -- Common patient descriptions
    synonyms TEXT[] DEFAULT '{}',
    baseline_priority INTEGER,
    questions JSONB DEFAULT '[]',     -- Embedded follow-up questions
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
```

**Note:** Questions are embedded in symptoms (not a separate table). This simplifies the data model.

#### health_issues
```sql
CREATE TABLE health_issues (
    id TEXT PRIMARY KEY,              -- e.g., "dis_common_cold"
    name TEXT NOT NULL,
    category_id TEXT REFERENCES categories(id),
    overview TEXT NOT NULL,
    aliases TEXT[] DEFAULT '{}',
    severity_class TEXT,              -- 'mild' | 'moderate' | 'severe' | 'critical'
    red_flag_ids TEXT[] DEFAULT '{}',
    baseline_product_ids TEXT[] DEFAULT '{}',
    baseline_remedy_ids TEXT[] DEFAULT '{}',
    status TEXT DEFAULT 'draft',      -- 'draft' | 'published' | 'deprecated'
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
```

#### products
```sql
CREATE TABLE products (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category_id TEXT REFERENCES categories(id),
    brand TEXT,
    npn TEXT,                         -- Natural Product Number
    formulation JSONB DEFAULT '[]',   -- [{ingredient, amount}]
    warnings TEXT[] DEFAULT '{}',
    recommended_dosage TEXT,
    duration_of_use TEXT,
    directions TEXT,
    flags JSONB DEFAULT '{"educational_only": false, "rx_reference": false}',
    linked_symptoms JSONB DEFAULT '[]', -- [{symptom_id, priority, notes}]
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
```

#### remedies
```sql
CREATE TABLE remedies (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category_id TEXT REFERENCES categories(id),
    action_type TEXT NOT NULL,        -- 'oral'|'topical'|'rest'|'hydration'|'diet'|etc.
    instructions TEXT NOT NULL,
    dosage_amount TEXT,
    duration TEXT,
    warnings TEXT[] DEFAULT '{}',
    linked_symptoms JSONB DEFAULT '[]',
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
```

#### red_flags
```sql
CREATE TABLE red_flags (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category_id TEXT REFERENCES categories(id),
    urgency TEXT NOT NULL,            -- 'urgent'|'emergency'|'clinician_soon'
    message TEXT NOT NULL,
    triggers JSONB DEFAULT '[]',
    linked_symptoms JSONB DEFAULT '[]',
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
```

### Food System Tables (Migration 006)

#### food_categories
```sql
CREATE TABLE food_categories (
    id TEXT PRIMARY KEY,              -- e.g., "fcat_vegetables"
    name TEXT NOT NULL,
    description TEXT,
    icon TEXT,                        -- UI icon identifier
    display_order INTEGER DEFAULT 0,
    status TEXT DEFAULT 'active',
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
```

#### foods
```sql
CREATE TABLE foods (
    id TEXT PRIMARY KEY,              -- e.g., "food_ginger"
    name TEXT NOT NULL,
    category_id TEXT REFERENCES food_categories(id),
    overview TEXT NOT NULL,
    benefits TEXT[] DEFAULT '{}',
    risks TEXT[] DEFAULT '{}',
    nutritional_context JSONB DEFAULT '{}',  -- Flexible properties
    preparation_tips TEXT,
    serving_suggestions TEXT,
    tags TEXT[] DEFAULT '{}',
    aliases TEXT[] DEFAULT '{}',
    image_url TEXT,                   -- Supabase Storage URL
    status TEXT DEFAULT 'draft',
    version INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
```

**nutritional_context properties:**
- `high_sugar`, `low_sugar`
- `inflammatory`, `anti_inflammatory`
- `cooling`, `heating`
- `high_fiber`, `high_protein`, `low_carb`
- `antioxidant_rich`, `probiotic`, `prebiotic`
- `hydrating`, `diuretic`, `acidic`, `alkaline`

### Link Tables (Many-to-Many)

#### disease_symptoms
```sql
CREATE TABLE disease_symptoms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    disease_id TEXT NOT NULL REFERENCES health_issues(id) ON DELETE CASCADE,
    symptom_id TEXT NOT NULL REFERENCES symptoms(id) ON DELETE CASCADE,
    weight DECIMAL(3,2) DEFAULT 0.5,  -- 0-1, how typical
    is_hallmark BOOLEAN DEFAULT FALSE,
    typical TEXT DEFAULT 'common',    -- 'common' | 'less_common'
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(disease_id, symptom_id)
);
```

#### health_issue_foods
```sql
CREATE TABLE health_issue_foods (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    health_issue_id TEXT NOT NULL REFERENCES health_issues(id) ON DELETE CASCADE,
    food_id TEXT NOT NULL REFERENCES foods(id) ON DELETE CASCADE,
    relationship_type TEXT NOT NULL,  -- 'include' | 'avoid'
    priority INTEGER DEFAULT 5,       -- 1-10
    reason TEXT,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(health_issue_id, food_id)
);
```

#### food_symptoms
```sql
CREATE TABLE food_symptoms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    food_id TEXT NOT NULL REFERENCES foods(id) ON DELETE CASCADE,
    symptom_id TEXT NOT NULL REFERENCES symptoms(id) ON DELETE CASCADE,
    relationship_type TEXT NOT NULL,  -- 'helps' | 'worsens'
    priority INTEGER DEFAULT 5,
    reason TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(food_id, symptom_id)
);
```

### Chat Tables

#### chat_sessions
```sql
CREATE TABLE chat_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id TEXT UNIQUE NOT NULL,
    case_type INTEGER,                -- 1 (natural) or 2 (structured)
    phase TEXT DEFAULT 'initial',
    health_issue_id TEXT REFERENCES health_issues(id),
    disease_id TEXT,
    symptoms_to_check TEXT[] DEFAULT '{}',
    confirmed_symptoms TEXT[] DEFAULT '{}',
    current_symptom_index INTEGER DEFAULT 0,
    current_question_index INTEGER DEFAULT 0,
    asked_questions TEXT[] DEFAULT '{}',
    answers JSONB DEFAULT '{}',
    adaptive_mode BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### chat_messages
```sql
CREATE TABLE chat_messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,               -- 'user' | 'assistant' | 'system'
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### llm_cache
```sql
CREATE TABLE llm_cache (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cache_key TEXT UNIQUE NOT NULL,
    cache_type TEXT NOT NULL,
    response TEXT NOT NULL,
    health_issue_name TEXT,
    symptom_name TEXT,
    hit_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ
);
```

### Security (RLS & Grants)

All tables have Row Level Security enabled:
- **Public read access** for health data (SELECT)
- **Service role only** for write operations (INSERT, UPDATE, DELETE)

---

## API Endpoints

### Health Checks

| Endpoint | Description |
|----------|-------------|
| `GET /health` | Basic health check |
| `GET /health/db` | Database connection test |
| `GET /health/cache` | LLM cache statistics |

### Chat API (`/api/v1`)

| Endpoint | Method | Rate Limit | Description |
|----------|--------|------------|-------------|
| `/chat/message` | POST | 20/min | Send chat message |
| `/chat/session/{id}` | GET | - | Get session history |
| `/chat/session/{id}` | DELETE | - | Clear session |
| `/chat/history` | GET | - | List chat sessions |

**Chat Request:**
```json
{
  "session_id": "uuid-string",
  "message": "I have a headache",
  "case": 1  // Optional: 1 = natural, 2 = structured
}
```

### Admin API (`/admin`)

All admin endpoints require `ADMIN_ENABLED=true` and are protected.

#### Health Issues
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/admin/health-issues` | GET | List all health issues |
| `/admin/health-issues` | POST | Create health issue |
| `/admin/health-issues/{id}` | GET | Get single health issue |
| `/admin/health-issues/{id}` | PUT | Update health issue |
| `/admin/health-issues/{id}` | DELETE | Delete health issue |

#### Symptoms
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/admin/symptoms` | GET | List all symptoms |
| `/admin/symptoms` | POST | Create symptom |
| `/admin/symptoms/{id}` | GET | Get single symptom |
| `/admin/symptoms/{id}` | PUT | Update symptom |
| `/admin/symptoms/{id}` | DELETE | Delete symptom |
| `/admin/symptoms/{id}/linked-products` | GET | Reverse lookup |
| `/admin/symptoms/{id}/linked-remedies` | GET | Reverse lookup |
| `/admin/symptoms/{id}/linked-red-flags` | GET | Reverse lookup |

#### Categories, Remedies, Products, Red Flags
Same CRUD pattern as above.

#### Foods
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/admin/foods` | GET | List foods (?category_id=) |
| `/admin/foods` | POST | Create food |
| `/admin/foods/{id}` | GET/PUT/DELETE | CRUD operations |

#### Food Categories
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/admin/food-categories` | GET/POST | List/Create |
| `/admin/food-categories/{id}` | GET/PUT/DELETE | CRUD |

#### File Uploads
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/admin/uploads/food-image` | POST | Upload food image (multipart) |
| `/admin/uploads/food-image/{filename}` | DELETE | Delete image |

---

## Frontend Applications

### Admin Panel Design System

The admin panel uses a **dark theme with golden accents**:

```css
/* Core colors (HSL format) */
--background: 220 14% 10%;           /* Dark base */
--foreground: 220 14% 96%;           /* Light text */
--primary: 45 93% 47%;               /* Gold accent */
--sidebar-background: 220 14% 8%;    /* Darker sidebar */
--sidebar-accent: 45 80% 40%;        /* Golden active state */
```

### Admin Panel Pages

1. **Dashboard** (`/dashboard`)
   - Real-time entity counts from API
   - Bar chart showing content distribution
   - Category summary cards

2. **Health Issues** (`/health-issues`)
   - List with search, status filter
   - Create/Edit modal with:
     - Basic info (name, overview, category, severity)
     - Aliases management
     - Symptom links (with weight, hallmark, typical)
     - Food links (include/avoid)
     - Red flag, product, remedy assignments
   - Status management (draft/published/deprecated)

3. **Symptoms** (`/symptoms`)
   - Embedded questions editor
   - Patient phrases and synonyms
   - Reverse lookup to see linked products/remedies/red-flags

4. **Foods** (`/foods`)
   - Image upload capability
   - Nutritional context editor (flexible JSONB)
   - Symptom links (helps/worsens)
   - Benefits and risks arrays
   - Status management

5. **Other Pages**
   - Categories, Red Flags, Remedies, Products
   - Food Categories
   - Placeholder pages for Users, Roles, Settings

### Sidebar Navigation

```tsx
const navigation = [
  { title: 'Project Overview', items: [
    { title: 'Dashboard', href: '/dashboard', icon: LayoutDashboard }
  ]},
  { title: 'Content Management', items: [
    { title: 'Health Issues', href: '/health-issues' },
    { title: 'Symptoms', href: '/symptoms' },
    { title: 'Categories', href: '/categories' },
    { title: 'Red Flags', href: '/red-flags' },
    { title: 'Remedies', href: '/remedies' },
    { title: 'Products', href: '/products' },
    { title: 'Foods', children: [
      { title: 'Foods', href: '/foods' },
      { title: 'Food Categories', href: '/food-categories' }
    ]}
  ]},
  { title: 'Authentication / Users', items: [
    { title: 'Users', href: '/users' },
    { title: 'Roles & Policies', href: '/roles' }
  ]},
  { title: 'System', items: [
    { title: 'Settings', href: '/settings' }
  ]}
];
```

---

## Chat System & AI Integration

### Two Chat Modes

#### Case 1: Natural Conversation
- User describes symptoms naturally
- LLM rephrases database questions into natural language
- LLM parses natural language answers back to structured data
- Session manager tracks conversation state

#### Case 2: Structured Q&A
- Follows embedded questions from symptoms
- Direct question-answer format
- No LLM involvement

### LLM Service Architecture

```python
class LLMService:
    """4-Level Cache Strategy"""

    def rephrase_symptom_check(symptom_name, health_issue_name, is_first):
        # Level 1: Check in-memory cache (instant)
        # Level 2: Check database cache (fast, ~10ms)
        # Level 3: Call OpenAI API (slow, ~500ms)
        # Level 4: Static fallback (instant, emergency)

    def parse_yes_no_answer(user_response) -> bool:
        # Pattern matching for common yes/no phrases
        # Falls back to LLM for ambiguous responses

    def parse_answer(user_response, question_type, options) -> dict:
        # Parses duration, scale, choice, etc.
```

### Cache Pre-warming

On server startup:
1. Load existing DB cache entries into memory
2. Background task generates missing cache entries
3. Rate-limited (0.1s between LLM calls)

```python
async def prewarm_cache():
    # Step 1: Load existing DB cache to memory
    loaded_count = _load_db_cache_to_memory()

    # Step 2: Schedule background generation
    asyncio.create_task(_prewarm_generate_missing())
```

### Recommendation Engine

The `RecommendationService` provides personalized recommendations:

1. **Get baseline recommendations** from health issue
2. **Get symptom-specific recommendations** from confirmed symptoms
3. **Merge and deduplicate** products, remedies
4. **Get food recommendations** (include/avoid) from both health issue and symptoms
5. **Format as markdown** for display

---

## Authentication & Security

### Supabase Auth Flow

1. User visits admin panel
2. `ProtectedRoute` checks Supabase session
3. Redirect to `/login` if no session
4. `signInWithPassword(email, password)` via Supabase
5. JWT stored in localStorage
6. Subsequent requests include `Authorization: Bearer <token>`
7. Backend validates JWT before processing

### Security Measures

1. **CORS** - Configurable allowed origins
2. **Security Headers**:
   - `X-Content-Type-Options: nosniff`
   - `X-Frame-Options: DENY`
   - `X-XSS-Protection: 1; mode=block`
   - `Referrer-Policy: strict-origin-when-cross-origin`
   - `Strict-Transport-Security` (production only)
3. **Rate Limiting** - IP-based with slowapi
4. **RLS** - Row Level Security in Supabase
5. **Admin Toggle** - `ADMIN_ENABLED` flag to disable in production

### Environment Keys

```bash
# Backend uses SERVICE ROLE key (bypasses RLS)
SUPABASE_KEY=service_role_key

# Frontend uses ANON key (respects RLS)
VITE_SUPABASE_ANON_KEY=anon_key
```

---

## Features Implemented

### Fully Working

- [x] Full CRUD for all 8 entity types (Health Issues, Symptoms, Categories, Red Flags, Remedies, Products, Foods, Food Categories)
- [x] Dashboard with real API data and charts
- [x] Dark theme admin panel with golden accents
- [x] Disease-Symptom links with weight, hallmark, typical
- [x] Health Issue-Food links (include/avoid)
- [x] Food-Symptom links (helps/worsens)
- [x] Embedded questions in symptoms
- [x] Reverse lookups (see what products link to a symptom)
- [x] Food image upload to Supabase Storage
- [x] Chat endpoint with Case 1 (natural) and Case 2 (structured)
- [x] LLM service with 4-level cache fallback
- [x] Cache pre-warming on server startup
- [x] Recommendation service with foods
- [x] Rate limiting on all endpoints
- [x] Security headers middleware
- [x] Retry logic for transient Supabase errors
- [x] Supabase Auth for admin panel

### Admin Panel UI

- [x] Responsive sidebar with collapsible groups
- [x] Mobile-friendly hamburger menu
- [x] DataTable with search and pagination
- [x] Form validation with Zod
- [x] Toast notifications
- [x] Loading states
- [x] Error handling

---

## Features In Progress

### Partially Implemented

- [ ] **Users Management** - Page exists but placeholder
- [ ] **Roles & Policies** - Page exists but placeholder
- [ ] **Settings** - Page exists but placeholder
- [ ] **Chatbot Frontend** - Structure exists, needs completion
- [ ] **Chat History** - Endpoint exists, UI incomplete

### Planned

- [ ] Multi-language support
- [ ] PDF export of recommendations
- [ ] Admin activity logging
- [ ] Email notifications for red flags
- [ ] Analytics dashboard

---

## Known Issues & Technical Debt

### Current Issues

1. **Transient Network Errors** - Occasionally `httpx.ReadError` on Supabase calls
   - **Mitigation:** Retry logic with exponential backoff implemented

2. **No Test Coverage** - No unit or integration tests
   - **Impact:** Higher risk of regressions

3. **Hardcoded Strings** - Some UI strings not internationalized
   - **Impact:** Localization difficult

### Technical Debt

1. **Duplicate Dependencies** - Both frontends have identical package.json
   - Consider shared packages or monorepo tooling (nx, turborepo)

2. **No Error Boundaries** - React apps don't have error boundaries
   - Unhandled errors could crash the app

3. **No Caching Strategy** - Frontend doesn't cache API responses
   - React Query configured but not optimized

4. **Missing TypeScript Strictness** - Some `any` types remain

5. **Console Logging** - Debug logs in production code

---

## Setup & Development

### Prerequisites

- Node.js 18+
- Python 3.14+
- Supabase account
- OpenAI API key

### Quick Start

```bash
# 1. Clone repository
git clone <repo-url>
cd The-Invisible-Healer-Project

# 2. Install dependencies
npm install
cd chatbot-frontend && npm install && cd ..
cd admin-frontend && npm install && cd ..

# 3. Setup backend
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your keys

# 5. Run migrations in Supabase SQL Editor
# Execute files 001-006 in order

# 6. Seed database
# Execute dataseed.sql

# 7. Start development
cd ..
npm run dev
```

### Development URLs

| Service | URL |
|---------|-----|
| Chatbot Frontend | http://localhost:5173 |
| Admin Frontend | http://localhost:5174 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

---

## Deployment Configuration

### Production Domains

| Service | Domain |
|---------|--------|
| Chatbot | https://theinvisiblehealer.com |
| Admin | https://admin.theinvisiblehealer.com |
| API | https://api.theinvisiblehealer.com |

### Environment Variables

**Backend (Railway/Render/Fly.io):**
```env
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_KEY=service_role_key
OPENAI_API_KEY=sk-xxx
ALLOWED_ORIGINS=https://theinvisiblehealer.com,https://admin.theinvisiblehealer.com
APP_ENV=production
ADMIN_ENABLED=true
```

**Admin Frontend (Vercel):**
```env
VITE_API_URL=https://api.theinvisiblehealer.com
VITE_SUPABASE_URL=https://xxx.supabase.co
VITE_SUPABASE_ANON_KEY=anon_key
```

**Chatbot Frontend (Vercel):**
```env
VITE_API_URL=https://api.theinvisiblehealer.com
```

### DNS Configuration (Hostinger)

```
A     @      → Vercel IP (chatbot)
CNAME admin  → cname.vercel-dns.com
CNAME api    → railway.app (or similar)
```

---

## Third-Party Integrations

### Supabase

- **Database:** PostgreSQL 15
- **Auth:** Email/password authentication
- **Storage:** `food-images` bucket for food photos
- **Project URL:** Set in `SUPABASE_URL`

### OpenAI

- **Model:** gpt-4o-mini
- **Temperature:** 0.3 (deterministic)
- **Timeout:** 10 seconds
- **Use Cases:**
  - Rephrase symptom questions naturally
  - Parse natural language answers
  - Format recommendation intros

---

## Summary for Developers

**The Invisible Healer** is a well-structured health chatbot project with:

**Strengths:**
- Clean separation of concerns (backend services, frontend features)
- Type-safe TypeScript and Pydantic models
- Flexible JSONB for extensible data (nutritional context, questions)
- Smart caching with 4-level fallback
- Comprehensive admin panel for content management
- Secure by default (RLS, rate limiting, security headers)

**Areas for Improvement:**
- No automated tests
- Some placeholder features
- Could benefit from monorepo tooling

**To Get Started:**
1. Review this document
2. Set up local environment
3. Run migrations and seed data
4. Start with `npm run dev`
5. Explore admin panel at localhost:5174
6. Test chat API at localhost:8000/docs

---

*Document generated for developer onboarding. Last updated: January 2026.*
