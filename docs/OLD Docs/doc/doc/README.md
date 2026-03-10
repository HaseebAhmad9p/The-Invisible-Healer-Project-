# The Invisible Healer - Project Documentation

A comprehensive health education and symptom assessment platform with an AI-powered chatbot and admin management system.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Documentation Index](#documentation-index)

## Overview

The Invisible Healer is a full-stack health technology platform consisting of:

1. **AI Health Chatbot** - An interactive symptom checker that guides users through health assessments
2. **Admin Panel** - Content management system for health data, professionals, and media
3. **Backend API** - FastAPI-based REST API with Supabase/PostgreSQL database

### Key Features

- **Symptom Assessment**: Intelligent question flow based on user symptoms
- **Health Education**: Blog posts, videos, and food/nutrition guidance
- **Professional Directory**: Doctor profiles with consultation booking
- **Content Management**: Full CRUD operations for all health entities
- **Multi-level Caching**: LLM response caching for instant responses
- **Security**: Rate limiting, CORS, RLS policies, URL validation

## Architecture

```
                                   Internet
                                      |
                    +----------------+----------------+
                    |                                 |
            [Chatbot Frontend]              [Admin Frontend]
             localhost:5173                  localhost:5174
                    |                                 |
                    +----------------+----------------+
                                     |
                              [FastAPI Backend]
                               localhost:8000
                                     |
                    +----------------+----------------+
                    |                |                |
             [Supabase DB]   [Supabase Storage]  [OpenAI API]
              PostgreSQL       Image Buckets      LLM Service
```

### Technology Stack

| Layer | Technology |
|-------|------------|
| **Chatbot Frontend** | React 18, TypeScript, Vite, TailwindCSS, shadcn/ui |
| **Admin Frontend** | React 18, TypeScript, Vite, TailwindCSS, shadcn/ui, React Query |
| **Backend** | Python 3.11+, FastAPI, Pydantic, Supabase-py |
| **Database** | PostgreSQL (via Supabase), Row Level Security |
| **Storage** | Supabase Storage (images) |
| **AI/LLM** | OpenAI API with 4-level cache |

## Project Structure

```
The-Invisible-Healer-Project/
├── backend/                    # FastAPI Backend
│   ├── app/
│   │   ├── admin/             # Admin API routes
│   │   │   ├── routes/        # Individual route modules
│   │   │   ├── router.py      # Main admin router
│   │   │   └── base.py        # Base CRUD operations
│   │   ├── api/v1/            # Public API (chat)
│   │   ├── core/              # Config, database, rate limiting
│   │   ├── schemas/           # Pydantic models
│   │   ├── services/          # Business logic
│   │   │   ├── chat/          # Chat flow handlers
│   │   │   └── storage/       # Supabase store
│   │   └── main.py            # FastAPI app
│   └── supabase/
│       ├── migrations/        # SQL migration files
│       └── seed_*.sql         # Seed data
│
├── admin-frontend/            # Admin Panel (React)
│   └── src/
│       ├── app/               # Routes configuration
│       ├── features/admin/    # Admin feature modules
│       │   ├── api/           # API client
│       │   ├── pages/         # Page components
│       │   └── types.ts       # TypeScript types
│       ├── layouts/           # App layouts
│       └── shared/            # Shared components (shadcn/ui)
│
├── chatbot-frontend/          # Chatbot (React)
│   └── src/
│       ├── components/        # Chat UI components
│       └── services/          # API services
│
└── doc/                       # Documentation
    ├── README.md              # This file
    ├── API.md                 # API documentation
    ├── DATABASE.md            # Database schema
    ├── FRONTEND.md            # Frontend documentation
    └── DEPLOYMENT.md          # Deployment guide
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Supabase account (or local Supabase)
- OpenAI API key (optional, for LLM features)

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Supabase and OpenAI credentials

# Run migrations (via Supabase dashboard or CLI)

# Start server
uvicorn app.main:app --reload --port 8000
```

### 2. Admin Frontend Setup

```bash
cd admin-frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env.local
# Set VITE_API_URL=http://localhost:8000

# Start development server
npm run dev  # Runs on localhost:5174
```

### 3. Chatbot Frontend Setup

```bash
cd chatbot-frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env.local
# Set VITE_API_URL=http://localhost:8000

# Start development server
npm run dev  # Runs on localhost:5173
```

## Documentation Index

| Document | Description |
|----------|-------------|
| [API.md](./API.md) | REST API endpoints, request/response formats |
| [DATABASE.md](./DATABASE.md) | Database schema, tables, relationships |
| [FRONTEND.md](./FRONTEND.md) | Frontend architecture, components, state |
| [DEPLOYMENT.md](./DEPLOYMENT.md) | Production deployment guide |

## Environment Variables

### Backend (.env)

```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
OPENAI_API_KEY=sk-your-openai-key
ADMIN_ENABLED=true
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:5174
```

### Frontend (.env.local)

```env
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

## Security Features

- **Rate Limiting**: API endpoints protected with slowapi
- **CORS**: Configurable allowed origins
- **Row Level Security**: PostgreSQL RLS policies on all tables
- **URL Validation**: Prevents javascript:/data: URI injection
- **Security Headers**: X-Content-Type-Options, X-Frame-Options, etc.
- **Input Validation**: Pydantic models with field validators

## License

Proprietary - All Rights Reserved
