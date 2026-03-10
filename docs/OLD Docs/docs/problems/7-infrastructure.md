# Pillar 7: Infrastructure Problems & Solutions

**Source:** MASTER-PROJECT-ANALYSIS.md Section 3.7

---

## Current State

Local development only - no production infrastructure.

---

## Production Architecture Options

### Option 1: Simple (Vercel + Railway)

```
┌─────────────────────────────────────────────────────────────┐
│                   SIMPLE ARCHITECTURE                        │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│   [Users] ──→ [Vercel CDN] ──→ [Frontend React App]          │
│                                      │                       │
│                                      │ API calls             │
│                                      ▼                       │
│                              [Railway Backend]               │
│                               FastAPI + Python               │
│                                      │                       │
│                                      ▼                       │
│                              [Supabase]                      │
│                           PostgreSQL + Auth                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘

Cost: ~$0-20/month for low traffic
Pros: Zero DevOps, auto-scaling, free tiers
Cons: Less control, cold starts
```

---

### Option 2: Professional (AWS/GCP)

```
┌─────────────────────────────────────────────────────────────┐
│                 PROFESSIONAL ARCHITECTURE                    │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   [Users] ──→ [CloudFlare] ──→ [ALB/Load Balancer]          │
│                                      │                       │
│                    ┌─────────────────┼─────────────────┐    │
│                    ▼                 ▼                 ▼    │
│              [ECS/Cloud Run]   [ECS/Cloud Run]   [ECS/Run]  │
│              Backend x3 (auto-scaled)                       │
│                    │                                        │
│                    ▼                                        │
│              [Redis/ElastiCache]  (session cache)           │
│                    │                                        │
│                    ▼                                        │
│              [RDS/CloudSQL]  (PostgreSQL)                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘

Cost: ~$100-500/month
Pros: Full control, better performance, compliance-ready
Cons: DevOps knowledge required
```

---

## Recommendation

**Start with Option 1 (Vercel + Railway)**, migrate to Option 2 when you hit scaling issues or need compliance.

---

## Deployment Checklist

### Frontend (Vercel)

1. Connect GitHub repo to Vercel
2. Set environment variables:
   - `VITE_API_URL`
   - `VITE_SUPABASE_URL`
   - `VITE_SUPABASE_ANON_KEY`
3. Configure build command: `npm run build`
4. Set output directory: `dist`

### Backend (Railway)

1. Connect GitHub repo to Railway
2. Set environment variables:
   - `SUPABASE_URL`
   - `SUPABASE_KEY` (service_role)
   - `OPENAI_API_KEY`
3. Configure start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

### Database (Supabase)

Already hosted - just ensure:
1. RLS policies are production-ready
2. Indexes are applied
3. Connection pooling is enabled (for high traffic)

---

## Monitoring Setup

### Recommended Tools

| Tool | Purpose | Cost |
|------|---------|------|
| **Sentry** | Error tracking | Free tier |
| **Vercel Analytics** | Frontend metrics | Included |
| **Railway Metrics** | Backend metrics | Included |
| **Supabase Dashboard** | DB monitoring | Included |

### Sentry Integration

```python
# backend/app/main.py
import sentry_sdk

sentry_sdk.init(
    dsn="your-sentry-dsn",
    traces_sample_rate=0.1,  # 10% of requests
    environment="production"
)
```

```typescript
// frontend/src/main.tsx
import * as Sentry from "@sentry/react";

Sentry.init({
  dsn: "your-sentry-dsn",
  environment: "production",
});
```

---

## Action Items

| Task | Effort | Priority |
|------|--------|----------|
| Deploy frontend to Vercel | 1 hour | HIGH |
| Deploy backend to Railway | 2 hours | HIGH |
| Set up Sentry | 1 hour | MEDIUM |
| Configure custom domain | 30 min | MEDIUM |
| Set up SSL certificates | Automatic | N/A |

---

## Cost Estimate (Simple Architecture)

| Service | Free Tier | Paid Tier |
|---------|-----------|-----------|
| Vercel | 100GB bandwidth | $20/month |
| Railway | $5 credit/month | ~$10-20/month |
| Supabase | 500MB DB, 50K MAU | $25/month |
| **Total** | **$0-5/month** | **$55-65/month** |
