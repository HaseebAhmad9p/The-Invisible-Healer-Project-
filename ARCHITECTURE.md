# The Invisible Healer - Architecture Documentation

## Overview

The Invisible Healer is an AI-powered health chatbot system with a separate admin panel for content management. The architecture follows a **monorepo structure with separate deployments** for security and maintainability.

---

## Architecture Decision

### Why Separate Admin Panel?

1. **Security Isolation** - Admin panel on a different subdomain reduces attack surface
2. **Access Control** - Easier to restrict network access (VPN, IP whitelisting)
3. **Independent Deployments** - Update admin without touching production chatbot
4. **No `/admin` Route Exposure** - Public users cannot discover admin endpoints

### Chosen Approach: Monorepo with Shared Backend

```
┌─────────────────────────────────────────────────────────────────┐
│                    PRODUCTION DEPLOYMENTS                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Chatbot Frontend                    Admin Frontend             │
│  ─────────────────                   ──────────────             │
│  URL: theinvisiblehealer.com         URL: admin.theinvisiblehealer.com
│  Host: Vercel / Netlify              Host: Vercel / Netlify    │
│  Source: /chatbot-frontend           Source: /admin-frontend   │
│                                                                 │
│            │                                │                   │
│            └──────────────┬─────────────────┘                   │
│                           │                                     │
│                           ▼                                     │
│                    Shared Backend API                           │
│                    ──────────────────                           │
│                    URL: api.theinvisiblehealer.com              │
│                         (or Railway/Render free URL)            │
│                    Host: Railway / Render / Fly.io              │
│                    Source: /backend                             │
│                           │                                     │
│                           ▼                                     │
│                       Supabase                                  │
│                    (PostgreSQL DB)                              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
The-Invisible-Healer-Project/
│
├── backend/                    # Shared FastAPI backend (serves both apps)
│   ├── app/
│   │   ├── main.py            # FastAPI entry point
│   │   ├── api/v1/            # Chatbot API endpoints
│   │   ├── admin/             # Admin API endpoints
│   │   ├── core/              # Configuration, DB, rate limiting
│   │   ├── services/          # Business logic, LLM integration
│   │   └── schemas/           # Pydantic models
│   ├── supabase/              # Database migrations & seeds
│   │   ├── migrations/        # SQL migration files
│   │   ├── dataseed.sql       # Production data
│   │   └── seed_case1.sql     # Test data
│   ├── scripts/               # Utility scripts
│   ├── docs/                  # Backend documentation
│   └── requirements.txt
│
├── chatbot-frontend/          # Public chatbot UI
│   ├── src/
│   │   └── features/
│   │       ├── chat/          # Chat interface
│   │       ├── auth/          # User authentication
│   │       ├── history/       # Chat history
│   │       └── settings/      # User settings
│   ├── docs/                  # Chatbot documentation
│   └── package.json
│
├── admin-frontend/            # Admin panel UI
│   ├── src/
│   │   └── features/
│   │       └── admin/         # Admin dashboard pages
│   ├── docs/                  # Admin documentation
│   └── package.json
│
├── docs/                      # Shared documentation
│   ├── MASTER-PROJECT-ANALYSIS.md
│   ├── Progress/              # Development logs
│   └── problems/              # Cross-cutting issues
│
└── package.json               # Root scripts for running all services
```

---

## Deployment URLs

| Component | Local Development | Production |
|-----------|-------------------|------------|
| Chatbot Frontend | `http://localhost:5173` | `https://theinvisiblehealer.com` |
| Admin Frontend | `http://localhost:5174` | `https://admin.theinvisiblehealer.com` |
| Backend API | `http://localhost:8000` | `https://api.theinvisiblehealer.com` (or hosting provider URL) |
| Database | Supabase | Supabase |

---

## Domain Configuration (Hostinger)

With your domain `theinvisiblehealer.com` on Hostinger:

| Type | Name | Points To |
|------|------|-----------|
| A/CNAME | `@` | Chatbot hosting (Vercel/Netlify) |
| CNAME | `admin` | Admin hosting (Vercel/Netlify) |
| CNAME | `api` | Backend hosting (Railway/Render) - optional |

**Note:** Subdomains are free. You only need one domain.

---

## Development Commands

```bash
# Run chatbot + backend (typical development)
npm run dev

# Run all three (chatbot + admin + backend)
npm run dev:all

# Run individually
npm run chatbot      # Chatbot frontend only
npm run admin        # Admin frontend only
npm run backend      # Backend only

# Build for production
npm run build:chatbot
npm run build:admin
```

---

## Security Layers

| Layer | Protection |
|-------|------------|
| Domain Separation | Admin on separate subdomain, not discoverable from main site |
| Network (Optional) | Cloudflare Access, IP whitelist, VPN for admin |
| Authentication | Admin requires special admin credentials |
| API Authorization | Backend checks `is_admin` role for admin endpoints |
| Database | Row Level Security (RLS) on Supabase |

---

## Environment Variables

### Backend (.env)
```
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_KEY=your_service_key
OPENAI_API_KEY=your_openai_key
CORS_ORIGINS=https://theinvisiblehealer.com,https://admin.theinvisiblehealer.com
```

### Chatbot Frontend (.env.local)
```
VITE_API_URL=https://api.theinvisiblehealer.com
```

### Admin Frontend (.env.local)
```
VITE_API_URL=https://api.theinvisiblehealer.com
```

---

## Technology Stack

| Layer | Technology |
|-------|------------|
| Chatbot Frontend | React, TypeScript, Vite, TailwindCSS, shadcn/ui |
| Admin Frontend | React, TypeScript, Vite, TailwindCSS, shadcn/ui |
| Backend | Python, FastAPI, Pydantic |
| Database | Supabase (PostgreSQL) |
| AI/LLM | OpenAI API |
| Hosting | Vercel/Netlify (frontends), Railway/Render (backend) |

---

## Data Flow

```
User (Chatbot)                    Admin User
     │                                 │
     ▼                                 ▼
theinvisiblehealer.com     admin.theinvisiblehealer.com
     │                                 │
     └──────────────┬──────────────────┘
                    │
                    ▼
            Backend API (FastAPI)
            ├── /api/v1/chat/*     (chatbot endpoints)
            └── /admin/*           (admin endpoints, role-protected)
                    │
                    ▼
              Supabase DB
         (health_issues, symptoms,
          remedies, products, etc.)
```

---

## Why This Architecture?

1. **One Backend** - No code duplication, single source of truth
2. **Two Frontends** - Separate deployments for security
3. **Shared Database** - Both apps work with the same data
4. **Scalable** - Can add more frontends (mobile app, etc.) easily
5. **Professional** - Industry-standard separation of concerns

---

## Database Schema

### Core Entities

| Table | Description | Primary Key Pattern |
|-------|-------------|---------------------|
| `health_issues` | Diseases and conditions | `dis_*` |
| `symptoms` | Health symptoms | `sym_*` |
| `remedies` | Home remedies | `rem_*` |
| `products` | Commercial products | `prod_*` |
| `foods` | Foods with nutritional data | `food_*` |
| `food_categories` | Food classification | `fcat_*` |

### Link Tables (Many-to-Many Relationships)

| Table | Links | Purpose |
|-------|-------|---------|
| `health_issue_symptoms` | Health Issues ↔ Symptoms | Which symptoms indicate which conditions |
| `health_issue_remedies` | Health Issues ↔ Remedies | Which remedies help which conditions |
| `health_issue_products` | Health Issues ↔ Products | Which products help which conditions |
| `health_issue_foods` | Health Issues ↔ Foods | Foods to include/avoid for conditions |
| `food_symptoms` | Foods ↔ Symptoms | Foods that help/worsen symptoms |

### Food System Schema

```sql
-- Food Categories
food_categories (
    id TEXT PRIMARY KEY,           -- fcat_fruits, fcat_vegetables, etc.
    name TEXT NOT NULL,
    description TEXT,
    icon TEXT,
    display_order INTEGER,
    status TEXT                    -- active, inactive
)

-- Foods
foods (
    id TEXT PRIMARY KEY,           -- food_ginger, food_banana, etc.
    name TEXT NOT NULL,
    category_id TEXT REFERENCES food_categories(id),
    overview TEXT NOT NULL,
    benefits TEXT[],               -- Array of benefit strings
    risks TEXT[],                  -- Array of risk strings
    nutritional_context JSONB,     -- Flexible properties (see below)
    preparation_tips TEXT,
    serving_suggestions TEXT,
    tags TEXT[],
    aliases TEXT[],
    image_url TEXT,
    status TEXT                    -- draft, published, deprecated
)

-- Health Issue ↔ Food Links
health_issue_foods (
    health_issue_id TEXT REFERENCES health_issues(id),
    food_id TEXT REFERENCES foods(id),
    relationship_type TEXT,        -- 'include' or 'avoid'
    priority INTEGER,
    reason TEXT,
    PRIMARY KEY (health_issue_id, food_id)
)

-- Food ↔ Symptom Links
food_symptoms (
    food_id TEXT REFERENCES foods(id),
    symptom_id TEXT REFERENCES symptoms(id),
    relationship_type TEXT,        -- 'helps' or 'worsens'
    notes TEXT,
    PRIMARY KEY (food_id, symptom_id)
)
```

### Nutritional Context JSONB Properties

The `nutritional_context` column uses JSONB for flexible nutritional properties:

| Property | Type | Description |
|----------|------|-------------|
| `high_sugar` | boolean | High in natural/added sugars |
| `low_sugar` | boolean | Low sugar content |
| `anti_inflammatory` | boolean | Has anti-inflammatory effects |
| `inflammatory` | boolean | May cause inflammation |
| `cooling` | boolean | Has cooling effect on body |
| `heating` | boolean | Has warming effect on body |
| `antioxidant_rich` | boolean | High in antioxidants |
| `high_fiber` | boolean | Good source of fiber |
| `high_protein` | boolean | Good protein source |
| `low_carb` | boolean | Low carbohydrate content |
| `probiotic` | boolean | Contains probiotics |
| `prebiotic` | boolean | Contains prebiotics |
| `hydrating` | boolean | High water content |
| `diuretic` | boolean | Has diuretic effects |
| `acidic` | boolean | Acidic pH |
| `alkaline` | boolean | Alkaline pH |

---

## API Endpoints

### Admin API (`/admin`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/admin/health-issues` | GET, POST | List/create health issues |
| `/admin/health-issues/{id}` | GET, PUT, DELETE | CRUD operations |
| `/admin/symptoms` | GET, POST | List/create symptoms |
| `/admin/symptoms/{id}` | GET, PUT, DELETE | CRUD operations |
| `/admin/remedies` | GET, POST | List/create remedies |
| `/admin/remedies/{id}` | GET, PUT, DELETE | CRUD operations |
| `/admin/products` | GET, POST | List/create products |
| `/admin/products/{id}` | GET, PUT, DELETE | CRUD operations |
| `/admin/foods` | GET, POST | List/create foods |
| `/admin/foods/{id}` | GET, PUT, DELETE | CRUD operations |
| `/admin/food-categories` | GET, POST | List/create food categories |
| `/admin/food-categories/{id}` | GET, PUT, DELETE | CRUD operations |
| `/admin/uploads/food-image` | POST | Upload food images |

### Chatbot API (`/api/v1`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/chat` | POST | Send message, get AI response |
| `/api/v1/chat/stream` | POST | Streaming chat response |
| `/api/v1/health` | GET | Health check |

---

## Backend Dependencies

### requirements.txt

```
# FastAPI and server
fastapi>=0.128.0
uvicorn[standard]>=0.40.0
python-multipart>=0.0.9      # Required for file uploads

# Supabase
supabase>=2.27.0

# Pydantic
pydantic>=2.12.0
pydantic-settings>=2.12.0

# HTTP client
httpx>=0.28.0

# Environment variables
python-dotenv>=1.2.0

# OpenAI (for LLM integration)
openai>=2.14.0

# Caching
cachetools>=6.2.0

# Rate limiting
slowapi>=0.1.9
```

---

## File Upload Architecture

Food images are uploaded to Supabase Storage:

```
Supabase Storage
└── food-images/                    # Storage bucket
    ├── food_ginger_1234567890.jpg
    ├── food_banana_1234567891.png
    └── ...
```

### Upload Flow

1. Admin selects image in Foods page
2. Frontend sends `POST /admin/uploads/food-image` with `multipart/form-data`
3. Backend uploads to Supabase Storage bucket `food-images`
4. Returns public URL
5. Frontend saves URL in food's `image_url` field

---

## Admin Frontend Pages

| Page | Route | Description |
|------|-------|-------------|
| Dashboard | `/` | Landing page with navigation cards |
| Health Issues | `/health-issues` | CRUD for diseases/conditions |
| Symptoms | `/symptoms` | CRUD for symptoms |
| Remedies | `/remedies` | CRUD for home remedies |
| Products | `/products` | CRUD for commercial products |
| Foods | `/foods` | CRUD for foods with nutritional data |
| Food Categories | `/food-categories` | Manage food classifications |

---

## Recommendation Engine

The chatbot provides personalized recommendations including foods:

```python
class RecommendationService:
    def get_foods_for_health_issue(health_issue_id: str) -> (foods_to_include, foods_to_avoid)
    def get_symptom_foods(symptom_ids: list) -> (helpful_foods, harmful_foods)
    def format_recommendations(health_issue_id: str) -> str
        # Returns formatted text including:
        # - Overview
        # - Related Symptoms
        # - Remedies
        # - Recommended Products
        # - Foods to Include (NEW)
        # - Foods to Avoid (NEW)
```

---

## Authentication Architecture

The admin panel uses **Supabase Auth** for secure JWT-based authentication.

### Authentication Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                    SUPABASE AUTH FLOW                           │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. User visits admin panel                                     │
│            │                                                    │
│            ▼                                                    │
│     ProtectedRoute checks session                               │
│            │                                                    │
│     ┌──────┴──────┐                                             │
│     │             │                                             │
│  No Session    Has Session                                      │
│     │             │                                             │
│     ▼             ▼                                             │
│  /login      Admin Dashboard                                    │
│     │                                                           │
│     ▼                                                           │
│  2. User enters credentials                                     │
│            │                                                    │
│            ▼                                                    │
│     Supabase Auth (signInWithPassword)                          │
│            │                                                    │
│            ▼                                                    │
│  3. Supabase returns JWT + Refresh Token                        │
│     (stored in localStorage automatically)                      │
│            │                                                    │
│            ▼                                                    │
│  4. Redirect to Admin Dashboard                                 │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Key Authentication Components

| Component | Location | Purpose |
|-----------|----------|---------|
| `supabase.ts` | `/src/lib/supabase.ts` | Supabase client configuration |
| `AuthContext` | `/src/features/auth/context/AuthContext.tsx` | Global auth state management |
| `ProtectedRoute` | `/src/features/auth/components/ProtectedRoute.tsx` | Route guard component |
| `LoginPage` | `/src/features/auth/pages/LoginPage.tsx` | Professional login UI |

### Environment Variables (Admin Frontend)

```bash
# .env.local
VITE_API_BASE_URL="http://127.0.0.1:8000/api/v1"

# Supabase Configuration
# Get from: Supabase Dashboard > Settings > API
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key-here  # Use anon key, NOT service role!
```

### Creating Admin Users

Admin users are created in Supabase:

1. Go to Supabase Dashboard > Authentication > Users
2. Click "Add User" > "Create New User"
3. Enter email and password
4. User can now log in to the admin panel

### Security Notes

- **Frontend uses anon key** - Safe to expose, has RLS restrictions
- **Backend uses service_role key** - Never expose, bypasses RLS
- **JWT auto-refresh** - Supabase handles token refresh automatically
- **Session persistence** - User stays logged in across browser sessions
