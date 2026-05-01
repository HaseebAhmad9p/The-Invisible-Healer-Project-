# The Invisible Healer - Setup Guide

## Prerequisites

- Python 3.11+
- Node.js 18+
- Supabase account

---

## 1. Database Setup (Supabase)

### Create Project

1. Go to [supabase.com](https://supabase.com) and create a new project
2. Note your project URL and API keys from **Settings > API**

### Run Migrations

Run these SQL files **in order** in the Supabase SQL Editor:

```
supabase/migrations/
├── 001_create_tables.sql      # Core tables
├── 002_create_indexes.sql     # Performance indexes
├── 003_create_triggers.sql    # Auto-update timestamps
├── 004_setup_rls.sql          # Row Level Security policies
└── 005_grant_permissions.sql  # Role permissions
```

Or run the combined schema:

```bash
# Copy contents of supabase/schema.sql and run in SQL Editor
```

---

## 2. Backend Setup

### Install Dependencies

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Configure Environment

```bash
# Copy example and fill in your values
cp .env.example .env
```

Edit `.env`:

```env
OPENAI_API_KEY=sk-your-key-here
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key  # NOT the anon key!
```

### Run Backend

```bash
uvicorn app.main:app --reload --port 8000
```

Backend runs at: `http://localhost:8000`

---

## 3. Frontend Setup

### Install Dependencies

```bash
cd frontend
npm install
```

### Configure Environment

```bash
cp .env.example .env.local
```

Edit `.env.local`:

```env
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key  # Use anon key for frontend
```

### Run Frontend

```bash
npm run dev
```

Frontend runs at: `http://localhost:5173`

---

## 4. API Keys Reference

| Key | Location | Use |
|-----|----------|-----|
| **service_role** | Backend `.env` | Full database access (bypasses RLS) |
| **anon** | Frontend `.env` | Limited access (respects RLS) |

> Never expose the `service_role` key to the frontend!

---

## 5. Project Structure

```
The-Invisible-Healer-Project/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # API endpoints
│   │   ├── admin/           # Admin routes
│   │   ├── core/            # Config, database
│   │   ├── schemas/         # Pydantic models
│   │   └── services/        # Business logic
│   ├── .env                 # Secrets (gitignored)
│   ├── .env.example         # Template
│   └── requirements.txt
├── frontend/
│   ├── src/
│   └── .env.local           # Secrets (gitignored)
├── supabase/
│   ├── migrations/          # SQL migrations
│   └── schema.sql           # Combined schema
└── .gitignore
```

---

## 6. Available Endpoints

### Health Checks

- `GET /health` - Basic health check
- `GET /health/db` - Database connection status
- `GET /health/cache` - LLM cache statistics

### Chat API

- `POST /api/v1/chat/message` - Send chat message
- `GET /api/v1/chat/session/{id}` - Get session history
- `DELETE /api/v1/chat/session/{id}` - Clear session

### Admin API

- `GET /admin/categories` - List categories
- `POST /admin/categories` - Create category
- Similar endpoints for: symptoms, health_issues, products, remedies, red_flags

---

## 7. Troubleshooting

### "Permission denied for table"

Run in Supabase SQL Editor:

```sql
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO service_role;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO service_role;
```

### ".env not loading"

Make sure you're running from the `backend/` directory:

```bash
cd backend
uvicorn app.main:app --reload
```

### "CORS error"

Check `ALLOWED_ORIGINS` in backend `.env` includes your frontend URL.

---

## 8. Development Workflow

1. Make database changes in `supabase/migrations/`
2. Run new migrations in Supabase SQL Editor
3. Update backend code if needed
4. Test with frontend

---

## Support

For issues, check the [problems.md](problems.md) file for known issues.
