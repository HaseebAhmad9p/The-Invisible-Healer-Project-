# The Invisible Healer - Backend API

Shared FastAPI backend serving both the chatbot and admin panel.

## Overview

This backend provides:
- Chat API endpoints for the chatbot
- Admin API endpoints for content management
- LLM integration with OpenAI
- Database operations with Supabase

## Deployment

**Production URL:** `https://api.theinvisiblehealer.com` (or hosting provider URL)

## Tech Stack

- Python 3.11+
- FastAPI
- Pydantic
- Supabase (PostgreSQL)
- OpenAI API
- SlowAPI (rate limiting)
- cachetools (caching)

## API Structure

```
/api/v1/
├── chat/              # Chatbot endpoints
│   ├── POST /message  # Send message, get AI response
│   └── ...
├── history/           # Chat history
│   ├── GET /sessions  # List user sessions
│   └── ...
└── ...

/admin/
├── health-issues/     # CRUD for health issues
├── symptoms/          # CRUD for symptoms
├── remedies/          # CRUD for remedies
├── products/          # CRUD for products
├── categories/        # CRUD for categories
├── red-flags/         # CRUD for red flags
└── lookups/           # Lookup data for forms
```

## Development

### Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your credentials
```

### Run

```bash
# From project root
npm run backend

# Or from backend directory
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

**Local URL:** `http://localhost:8000`
**API Docs:** `http://localhost:8000/docs`

## Environment Variables

Create `.env`:
```
# Supabase
SUPABASE_URL=your_supabase_project_url
SUPABASE_SERVICE_KEY=your_service_role_key

# OpenAI
OPENAI_API_KEY=your_openai_api_key

# CORS (comma-separated origins)
CORS_ORIGINS=http://localhost:5173,http://localhost:5174

# Optional
DEBUG=true
```

## Project Structure

```
backend/
├── app/
│   ├── main.py            # FastAPI app entry point
│   ├── api/
│   │   └── v1/
│   │       ├── chat.py           # Chat message endpoints
│   │       └── chat_history.py   # Session history endpoints
│   ├── admin/
│   │   ├── router.py      # Admin router
│   │   ├── base.py        # Base CRUD operations
│   │   └── routes/        # Entity-specific routes
│   ├── core/
│   │   ├── config.py      # Settings & environment
│   │   ├── database.py    # Supabase client
│   │   ├── llm_rules.py   # LLM response rules
│   │   └── rate_limit.py  # Rate limiting config
│   ├── services/
│   │   ├── llm_service.py         # OpenAI integration
│   │   └── chat/                  # Chat workflow handlers
│   └── schemas/           # Pydantic models
│
├── supabase/              # Database management
│   ├── migrations/        # SQL migration files
│   │   ├── 001_create_tables.sql
│   │   ├── 002_create_indexes.sql
│   │   ├── 003_create_triggers.sql
│   │   ├── 004_setup_rls.sql
│   │   └── 005_grant_permissions.sql
│   ├── dataseed.sql       # Production seed data (40 diseases)
│   └── seed_case1.sql     # Test data for Case 1
│
├── scripts/               # Utility scripts
│   ├── seed_data.py       # Database seeding
│   └── migrate_to_supabase.py
│
├── docs/                  # Backend documentation
│   ├── Architecture/      # Database architecture docs
│   ├── Case 1 (knows)/    # Case 1 flow documentation
│   └── problems.md        # Known issues
│
└── requirements.txt
```

## CORS Configuration

The backend must allow requests from both frontends:

**Development:**
- `http://localhost:5173` (chatbot)
- `http://localhost:5174` (admin)

**Production:**
- `https://theinvisiblehealer.com`
- `https://admin.theinvisiblehealer.com`

## Security

| Endpoint Type | Access |
|---------------|--------|
| `/api/v1/*` | Public (with rate limiting) |
| `/admin/*` | Requires admin authentication |

## Deployment

Recommended hosts:
- Railway
- Render
- Fly.io

All offer free tiers for small projects.

## Database

### Migrations

Run migrations in order in Supabase SQL editor:
```
supabase/migrations/001_create_tables.sql
supabase/migrations/002_create_indexes.sql
supabase/migrations/003_create_triggers.sql
supabase/migrations/004_setup_rls.sql
supabase/migrations/005_grant_permissions.sql
```

### Seed Data

```bash
# Production data (40 diseases)
psql -f supabase/dataseed.sql

# Test data for Case 1
psql -f supabase/seed_case1.sql
```

## Related

- [Chatbot Frontend](../chatbot-frontend/README.md)
- [Admin Frontend](../admin-frontend/README.md)
- [Architecture](../ARCHITECTURE.md) - Overall system design
