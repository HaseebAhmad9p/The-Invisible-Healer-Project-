# Deployment Guide

This guide covers deploying The Invisible Healer to production environments.

## Architecture Overview

```
                    ┌─────────────────────────────────────────┐
                    │            Load Balancer/CDN            │
                    │         (Cloudflare, Vercel, etc.)      │
                    └────────────────┬────────────────────────┘
                                     │
              ┌──────────────────────┼──────────────────────┐
              │                      │                      │
              ▼                      ▼                      ▼
    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
    │ Chatbot Frontend│    │ Admin Frontend  │    │  Backend API    │
    │   (Static)      │    │   (Static)      │    │   (FastAPI)     │
    │                 │    │                 │    │                 │
    │ chat.example.com│    │admin.example.com│    │ api.example.com │
    └─────────────────┘    └─────────────────┘    └────────┬────────┘
                                                           │
                                     ┌─────────────────────┼─────────────────────┐
                                     │                     │                     │
                                     ▼                     ▼                     ▼
                           ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐
                           │    Supabase     │   │Supabase Storage │   │   OpenAI API    │
                           │   PostgreSQL    │   │  (Images)       │   │   (Optional)    │
                           └─────────────────┘   └─────────────────┘   └─────────────────┘
```

---

## Prerequisites

- **Supabase Account**: Database and storage
- **Hosting Platform**: Vercel, Railway, Render, or similar
- **Domain Names**: For frontend and API
- **OpenAI API Key** (optional): For LLM features

---

## 1. Supabase Setup

### Create Project

1. Go to [supabase.com](https://supabase.com)
2. Create a new project
3. Note down:
   - Project URL: `https://xxxxx.supabase.co`
   - Service Role Key: `eyJ...` (for backend)
   - Anon Key: `eyJ...` (for frontend auth)

### Run Migrations

Apply migrations in order via the SQL Editor:

```sql
-- Run each file in order
-- 001_create_tables.sql
-- 002_create_indexes.sql
-- 003_create_triggers.sql
-- 004_setup_rls.sql
-- 005_grant_permissions.sql
-- 006_create_foods_tables.sql
-- 007_create_content_tables.sql
```

Or use Supabase CLI:

```bash
cd backend
supabase login
supabase link --project-ref your-project-ref
supabase db push
```

### Create Storage Buckets

Create these buckets in Supabase Storage:

| Bucket Name | Public | Description |
|-------------|--------|-------------|
| `food-images` | Yes | Food item images |
| `blog-covers` | Yes | Blog post cover images |
| `video-thumbnails` | Yes | Video thumbnail images |
| `doctor-photos` | Yes | Doctor profile photos |

Set bucket policies:

```sql
-- Allow public read for all buckets
CREATE POLICY "Public read access"
ON storage.objects FOR SELECT
USING (bucket_id IN ('food-images', 'blog-covers', 'video-thumbnails', 'doctor-photos'));

-- Allow service role upload/delete
CREATE POLICY "Service role full access"
ON storage.objects FOR ALL
USING (auth.role() = 'service_role');
```

### Seed Data (Optional)

Run seed files for initial data:

```sql
-- backend/supabase/seed_categories.sql
-- backend/supabase/seed_symptoms.sql
-- etc.
```

---

## 2. Backend Deployment

### Option A: Railway

1. Create account at [railway.app](https://railway.app)
2. Connect GitHub repository
3. Configure service:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

4. Set environment variables:

```env
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_KEY=your-service-role-key
OPENAI_API_KEY=sk-your-key
ADMIN_ENABLED=true
ALLOWED_ORIGINS=https://chat.example.com,https://admin.example.com
```

### Option B: Render

1. Create account at [render.com](https://render.com)
2. New Web Service → Connect repo
3. Configure:
   - **Root Directory**: `backend`
   - **Environment**: Python 3.11
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

4. Add environment variables in dashboard

### Option C: Docker

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and deploy:

```bash
docker build -t invisible-healer-api .
docker run -p 8000:8000 \
  -e SUPABASE_URL=https://xxx.supabase.co \
  -e SUPABASE_KEY=xxx \
  -e ADMIN_ENABLED=true \
  invisible-healer-api
```

### Option D: Fly.io

```toml
# backend/fly.toml
app = "invisible-healer-api"
primary_region = "iad"

[build]
  dockerfile = "Dockerfile"

[http_service]
  internal_port = 8000
  force_https = true
  auto_stop_machines = true
  auto_start_machines = true
  min_machines_running = 1

[env]
  ADMIN_ENABLED = "true"
```

Deploy:

```bash
cd backend
fly launch
fly secrets set SUPABASE_URL=xxx SUPABASE_KEY=xxx OPENAI_API_KEY=xxx
fly deploy
```

---

## 3. Frontend Deployment

Both frontends are static sites and can be deployed to any static hosting.

### Option A: Vercel (Recommended)

1. Go to [vercel.com](https://vercel.com)
2. Import repository
3. Configure:
   - **Framework Preset**: Vite
   - **Root Directory**: `admin-frontend` or `chatbot-frontend`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`

4. Environment variables:

```env
VITE_API_URL=https://api.example.com
VITE_SUPABASE_URL=https://xxx.supabase.co
VITE_SUPABASE_ANON_KEY=xxx
```

5. Deploy both frontends:
   - `admin-frontend` → `admin.example.com`
   - `chatbot-frontend` → `chat.example.com`

### Option B: Netlify

```toml
# admin-frontend/netlify.toml
[build]
  command = "npm run build"
  publish = "dist"

[[redirects]]
  from = "/*"
  to = "/index.html"
  status = 200
```

### Option C: Cloudflare Pages

1. Connect repository in Cloudflare dashboard
2. Configure build:
   - **Build command**: `npm run build`
   - **Build output**: `dist`
   - **Root directory**: `admin-frontend`

3. Add environment variables

---

## 4. Domain Configuration

### DNS Setup

| Subdomain | Target | Purpose |
|-----------|--------|---------|
| `api.example.com` | Backend host | API endpoints |
| `admin.example.com` | Admin frontend | Admin panel |
| `chat.example.com` | Chatbot frontend | User chatbot |

### SSL/TLS

All platforms above provide automatic HTTPS. Ensure:
- Force HTTPS redirects
- HSTS headers (backend adds these automatically)

---

## 5. Environment Variables

### Backend (Production)

```env
# Required
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_KEY=eyJ...service-role-key...

# Optional - LLM features
OPENAI_API_KEY=sk-...

# Security
ADMIN_ENABLED=true
ALLOWED_ORIGINS=https://chat.example.com,https://admin.example.com

# Optional - customize rate limits
CHAT_RATE_LIMIT=20/minute
```

### Frontend (Production)

```env
# Admin Frontend
VITE_API_URL=https://api.example.com
VITE_SUPABASE_URL=https://xxxxx.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...anon-key...

# Chatbot Frontend
VITE_API_URL=https://api.example.com
```

---

## 6. Security Checklist

### Pre-Deployment

- [ ] Remove all development secrets from code
- [ ] Verify `.env` files are in `.gitignore`
- [ ] Review RLS policies are active on all tables
- [ ] Test API endpoints return proper errors (no stack traces)
- [ ] Verify CORS is configured correctly

### Post-Deployment

- [ ] Test health endpoints: `/health`, `/health/db`
- [ ] Verify admin endpoints require proper access
- [ ] Test rate limiting on chat endpoints
- [ ] Check security headers with [securityheaders.com](https://securityheaders.com)
- [ ] Monitor error logs for issues

### Supabase Security

- [ ] Enable RLS on all tables
- [ ] Use service role key only on backend
- [ ] Use anon key only on frontend
- [ ] Set up database backups
- [ ] Enable Point-in-Time Recovery

---

## 7. Monitoring & Logging

### Health Checks

Configure your platform to ping:

```
GET https://api.example.com/health
GET https://api.example.com/health/db
```

### Logging

Backend logs to stdout by default. Most platforms capture this automatically.

Configure log level:

```python
# In production, you might want
import logging
logging.basicConfig(level=logging.WARNING)
```

### Error Tracking (Optional)

Add Sentry for error tracking:

```bash
pip install sentry-sdk
```

```python
# app/main.py
import sentry_sdk

sentry_sdk.init(
    dsn="https://xxx@sentry.io/xxx",
    traces_sample_rate=0.1,
)
```

---

## 8. Scaling Considerations

### Database

- Enable Supabase connection pooling
- Consider read replicas for high traffic
- Index frequently queried columns

### Backend

- Deploy multiple instances behind load balancer
- Use Redis for session storage (if scaling horizontally)
- Configure proper connection pooling

### Frontend

- Use CDN for static assets (Vercel/Netlify do this automatically)
- Enable browser caching
- Optimize images (Supabase does this with transformations)

### Caching

The backend implements 4-level LLM caching:
1. In-memory cache (fastest, per-instance)
2. Database cache (persistent)
3. OpenAI API call (fallback)
4. Static responses (offline fallback)

Monitor cache stats:
```
GET https://api.example.com/health/cache
```

---

## 9. Backup Strategy

### Database Backups

Supabase provides:
- Daily automatic backups (Pro plan)
- Point-in-Time Recovery (Pro plan)

Manual backup:

```bash
pg_dump "postgresql://user:pass@host:5432/postgres" > backup.sql
```

### Storage Backups

Supabase Storage files can be backed up via API or dashboard export.

---

## 10. Troubleshooting

### Common Issues

**CORS Errors**
- Verify `ALLOWED_ORIGINS` includes your frontend URLs
- Check for trailing slashes
- Ensure protocol matches (https vs http)

**Database Connection Failed**
- Verify `SUPABASE_URL` and `SUPABASE_KEY`
- Check Supabase dashboard for service status
- Verify IP allowlist if enabled

**File Upload Failed**
- Check storage bucket exists
- Verify bucket is public
- Check file size limits (5MB default)

**Rate Limiting**
- Chat endpoint limited to 20/minute per IP
- Increase via `CHAT_RATE_LIMIT` env var

### Debug Mode

Temporarily enable debug logging:

```python
import logging
logging.getLogger("app").setLevel(logging.DEBUG)
```

---

## 11. CI/CD (Optional)

### GitHub Actions

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  deploy-backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Deploy to Railway
        uses: bervProject/railway-deploy@main
        with:
          railway_token: ${{ secrets.RAILWAY_TOKEN }}
          service: backend

  deploy-admin:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Deploy to Vercel
        uses: amondnet/vercel-action@v25
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.ORG_ID }}
          vercel-project-id: ${{ secrets.PROJECT_ID }}
          working-directory: admin-frontend
```

---

## Quick Start Deployment

For fastest deployment:

1. **Supabase**: Create project, run migrations
2. **Backend**: Deploy to Railway with env vars
3. **Frontends**: Deploy to Vercel with env vars
4. **DNS**: Point domains to services
5. **Test**: Verify all health endpoints

Estimated time: 30-60 minutes
