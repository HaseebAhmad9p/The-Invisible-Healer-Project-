# THE INVISIBLE HEALER - Master Project Analysis

**Date Generated:** January 12, 2026
**Document Version:** 2.0 (Developer-Grade Edition)
**Purpose:** Comprehensive analysis with production-grade recommendations, implementation guides, and decision rationale.

---

## TABLE OF CONTENTS

1. [Executive Summary](#1-executive-summary)
2. [Database Issues from Supabase Advisor](#2-database-issues-from-supabase-advisor)
3. [The 7 Pillars - Deep Analysis](#3-the-7-pillars---deep-analysis)
4. [Case 2 Implementation Design](#4-case-2-implementation-design)
5. [Production-Grade Solutions](#5-production-grade-solutions)
6. [Feature Implementation Details](#6-feature-implementation-details)
7. [Complete File Reference](#7-complete-file-reference)
8. [Action Items & Roadmap](#8-action-items--roadmap)

---

# 1. EXECUTIVE SUMMARY

## Current State: MVP with Critical Issues

| Aspect | Status | Verdict |
|--------|--------|---------|
| **Core Functionality** | Case 1 works | Ready for demo |
| **Security** | Critical gaps | NOT production ready |
| **Database** | Well-designed but needs optimization | 80% ready |
| **Scalability** | Not tested | Unknown |
| **Case 2** | Not implemented | Needs DB additions |

## What's Working Well

- Multi-level LLM caching (memory → DB → API → fallback)
- Session state management
- Admin CRUD operations
- Database schema design (supports both cases)
- Frontend component architecture

## What's Broken/Missing

| Issue | Why It's Critical | Fix Complexity |
|-------|-------------------|----------------|
| **API keys in Git** | Can be stolen, costs you money | 1 day |
| **No authentication** | Anyone can use/abuse the system | 2-3 weeks |
| **RLS too permissive** | Anyone can read ALL chat history | 2-3 days |
| **Missing indexes** | Slow queries at scale | 1 day |
| **No rate limiting** | DoS vulnerability | 2-3 days |

---

# 2. DATABASE ISSUES FROM SUPABASE ADVISOR

## What Your Screenshots Show

Based on the Supabase Performance Advisor screenshots you shared:

### Issue 1: RLS Policy Always True

**Tables Affected:** `chat_messages`, `chat_sessions`, `llm_cache`

**What This Means:**
```sql
-- Current (DANGEROUS)
CREATE POLICY "chat_sessions_public" ON chat_sessions
    FOR ALL USING (true) WITH CHECK (true);
-- This means: ANYONE can read/write ANY session
```

**Why This Is Bad:**
- User A can read User B's medical conversations
- Anyone can delete anyone's chat history
- Violates HIPAA/GDPR if you handle real medical data
- An attacker can scrape ALL user conversations

**Why It Happened:**
You likely did this for quick development - no auth system means no way to filter by user. The `true` policy was a shortcut.

**Production Fix:**

```sql
-- OPTION 1: Session-based isolation (if no user auth)
-- Allow access only to your own session via RLS
CREATE POLICY "chat_sessions_own_session" ON chat_sessions
    FOR ALL
    USING (session_id = current_setting('app.session_id', true))
    WITH CHECK (session_id = current_setting('app.session_id', true));

-- Set session context from backend before queries:
-- await supabase.rpc('set_session_context', { session_id: 'user-session-123' })

-- OPTION 2: User-based isolation (RECOMMENDED for production)
-- Add user_id column and filter by authenticated user
ALTER TABLE chat_sessions ADD COLUMN user_id UUID REFERENCES auth.users(id);

CREATE POLICY "chat_sessions_own_user" ON chat_sessions
    FOR ALL
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());
```

**Recommendation:** Option 2 (user-based) is the production standard. Option 1 is a temporary fix if you need to ship without auth.

---

### Issue 2: Function Search Path Mutable

**Affected:** `update_updated_at_column` function

**What This Means:**
```sql
-- Current (vulnerable)
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();  -- NOW() could be hijacked
    RETURN NEW;
END;
$$ language 'plpgsql';
-- No search_path specified
```

**Why This Is Bad:**
- An attacker could create a malicious `NOW()` function in their schema
- When your trigger runs, it might call the attacker's function
- This is a SQL injection vector at the database level

**Production Fix:**
```sql
-- Add SECURITY DEFINER and set search_path
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';
```

---

### Issue 3: Unindexed Foreign Keys

**Affected:** `chat_sessions.health_issue_id`

**What This Means:**
```sql
-- chat_sessions has:
health_issue_id TEXT REFERENCES health_issues(id)
-- But NO INDEX on health_issue_id
```

**Why This Is Bad:**
- When you JOIN chat_sessions with health_issues, PostgreSQL does a full table scan
- At 10,000 sessions: ~100ms query time
- At 1,000,000 sessions: ~10+ seconds (app appears frozen)

**Why the Advisor Says "Unused Index":**
Your indexes exist in the migration file but were never applied, OR the indexes exist but your queries don't hit them (wrong query patterns).

**Production Fix:**
```sql
-- Run these immediately
CREATE INDEX IF NOT EXISTS idx_chat_sessions_health_issue
    ON chat_sessions(health_issue_id);

-- Also add compound indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_chat_sessions_lookup
    ON chat_sessions(session_id, health_issue_id);

-- For time-based queries
CREATE INDEX IF NOT EXISTS idx_chat_sessions_created
    ON chat_sessions(created_at DESC);
```

---

### Issue 4: Query Performance Analysis

From your Query Performance screenshot:

| Query | Time | Problem |
|-------|------|---------|
| `LOCK TABLE "realtime"."schema_migrations"` | 87.4% / 13m 25s | Supabase internal, ignore |
| `with table_privileges...` | 6.1% / 56s | Supabase internal |
| Real app queries | <1% | Good, but low traffic |

**What This Tells Us:**
- Your app queries are fast (low traffic)
- Most time is Supabase internal operations
- Once you have real users, watch for queries that spike

---

### Issue 5: Auth Connection Management

**What the Advisor Says:**
"Using a percentage based allocation connection strategy for Auth can help to improve..."

**What This Means:**
Supabase Auth is using fixed connection counts. At scale, this can cause connection exhaustion.

**Why You Don't Need to Fix This Yet:**
- This matters at 1000+ concurrent users
- For MVP, the default is fine
- Revisit when you see `too many connections` errors

---

## Database Health Summary

| Issue | Severity | Fix Now? | Effort |
|-------|----------|----------|--------|
| RLS too permissive | **CRITICAL** | YES | 2-3 hours |
| Function search_path | HIGH | YES | 30 min |
| Missing indexes | HIGH | YES | 1 hour |
| Unused indexes | MEDIUM | Later | 1 hour |
| Auth connections | LOW | No | N/A |

---

# 3. THE 7 PILLARS - DEEP ANALYSIS

## 3.1 FRONTEND

### What's Good
- Modern stack (React 18, TypeScript, Vite)
- Component architecture is clean
- shadcn/ui for consistent design
- React Query ready (though underutilized)

### What's Bad & Why

**Problem 1: No Error Boundaries**

```tsx
// CURRENT: If ChatWindow crashes, entire app crashes
function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/chat" element={<Chat />} /> {/* Crash = white screen */}
      </Routes>
    </BrowserRouter>
  );
}
```

**Why This Happens:**
React's default behavior is to unmount the entire tree on unhandled errors. Without error boundaries, one bug in a child component kills your whole app.

**Production Fix:**
```tsx
// Create ErrorBoundary.tsx
class ErrorBoundary extends React.Component<
  { children: React.ReactNode; fallback?: React.ReactNode },
  { hasError: boolean }
> {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: React.ErrorInfo) {
    // Send to Sentry/LogRocket
    console.error('UI Error:', error, info);
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback || <ErrorFallback />;
    }
    return this.props.children;
  }
}

// Usage
function App() {
  return (
    <ErrorBoundary fallback={<ErrorPage />}>
      <BrowserRouter>
        <Routes>...</Routes>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
```

---

**Problem 2: Session ID Management**

```typescript
// CURRENT in useChat.ts
const getSessionId = (): string => {
  let id = sessionStorage.getItem('tih_session_id');
  if (!id) {
    id = crypto.randomUUID?.() || `session_${Date.now()}`;
    sessionStorage.setItem('tih_session_id', id);
  }
  return id;
};
```

**What's Wrong:**
- `sessionStorage` = lost when tab closes
- User refreshes chat → loses entire conversation
- User opens new tab → different session (confusing)

**Better Approach:**
```typescript
// Use localStorage for persistence across tabs/sessions
const getSessionId = (): string => {
  // Check URL first (for shareable links)
  const urlParams = new URLSearchParams(window.location.search);
  const urlSession = urlParams.get('session');
  if (urlSession) return urlSession;

  // Then check localStorage
  let id = localStorage.getItem('tih_session_id');
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem('tih_session_id', id);
  }
  return id;
};

// For new chat, explicitly clear
const startNewSession = () => {
  const newId = crypto.randomUUID();
  localStorage.setItem('tih_session_id', newId);
  return newId;
};
```

---

### Frontend Decision Matrix

| Approach | Pros | Cons | Verdict |
|----------|------|------|---------|
| **Current (sessionStorage)** | Simple | Data lost on close | Bad for UX |
| **localStorage** | Persists | Shared across tabs | Good default |
| **URL-based sessions** | Shareable | Complex | Good for support |
| **Backend-managed** | Most robust | Requires auth | Best long-term |

**Recommendation:** Use localStorage now, migrate to backend-managed when you add auth.

---

## 3.2 BACKEND

### What's Good
- FastAPI is the right choice (async, fast, auto-docs)
- LLM caching is well-designed
- Pydantic validation catches bad input

### What's Bad & Why

**Problem 1: chat.py is 1000+ Lines**

**Why This Happened:**
Fast iteration during MVP. All logic in one file for quick changes.

**Why It's Bad:**
- Hard to test individual functions
- Merge conflicts in team development
- Finding bugs is like finding needle in haystack
- No separation of concerns

**Production Refactor:**
```
backend/app/
├── api/v1/
│   └── chat.py                    # Only route handlers (~100 lines)
├── services/
│   ├── chat/
│   │   ├── __init__.py
│   │   ├── session_manager.py     # Session CRUD (~150 lines)
│   │   ├── health_issue_matcher.py # Matching logic (~100 lines)
│   │   ├── symptom_checker.py     # Symptom flow (~150 lines)
│   │   ├── recommendation_engine.py # Recommendations (~100 lines)
│   │   └── conversation_handler.py # State machine (~200 lines)
│   └── llm_service.py             # Already good
└── models/
    └── chat_state.py              # State machine definition
```

**How To Refactor Without Breaking:**
```python
# Step 1: Extract one function at a time
# Before (in chat.py)
def _search_health_issues(query: str) -> list[dict]:
    # 50 lines of code
    pass

# After (create services/chat/health_issue_matcher.py)
# backend/app/services/chat/health_issue_matcher.py
class HealthIssueMatcher:
    def __init__(self, store: SupabaseStore):
        self.store = store

    def search(self, query: str) -> list[dict]:
        # Same 50 lines, now testable
        pass

# In chat.py, import and use
from app.services.chat.health_issue_matcher import HealthIssueMatcher
matcher = HealthIssueMatcher(store)
results = matcher.search(query)
```

---

**Problem 2: No Rate Limiting**

**Current State:**
```python
# Anyone can call this unlimited times
@router.post("/message")
async def send_msg(payload: ChatRequest):
    # Process message
    # Call OpenAI (costs money)
    pass
```

**Why This Is Dangerous:**
- Attacker writes script: `while true; do curl -X POST /chat/message; done`
- Your OpenAI bill: $10,000+
- Your server: crashes from memory exhaustion

**Production Fix Options:**

| Option | Pros | Cons | Best For |
|--------|------|------|----------|
| **slowapi** (Python) | Simple, in-process | Single server only | MVP |
| **Redis + rate limit** | Distributed, fast | Extra infrastructure | Production |
| **Cloudflare/API Gateway** | Zero code, DDoS protection | Costs money | Enterprise |

**Implementation (slowapi - Recommended for Now):**
```python
# backend/app/core/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

# backend/app/main.py
from app.core.rate_limit import limiter
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# backend/app/api/v1/chat.py
from app.core.rate_limit import limiter

@router.post("/message")
@limiter.limit("10/minute")  # 10 requests per minute per IP
async def send_msg(request: Request, payload: ChatRequest):
    pass
```

**Why slowapi over alternatives:**
- Built for FastAPI
- No Redis required (uses in-memory by default)
- Can upgrade to Redis later without code changes
- Battle-tested library

---

**Problem 3: Using print() instead of logging**

```python
# CURRENT (bad)
print(f"[SEARCH ERROR] {e}")  # Goes nowhere in production

# PRODUCTION (good)
import logging
logger = logging.getLogger(__name__)
logger.error(f"Health issue search failed", exc_info=True, extra={
    "query": query,
    "session_id": session_id
})
```

**Why print() is Bad:**
- No log levels (can't filter errors from info)
- No timestamps
- No structured data for log aggregation
- Lost in containerized environments

**Production Logging Setup:**
```python
# backend/app/core/logging.py
import logging
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_obj = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
        }
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
        if hasattr(record, 'extra'):
            log_obj.update(record.extra)
        return json.dumps(log_obj)

def setup_logging():
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    logging.root.handlers = [handler]
    logging.root.setLevel(logging.INFO)
```

---

## 3.3 DATABASE

### Current Schema Assessment

**Is It Ready for Case 2?**

Let me analyze what Case 2 needs vs what exists:

| Case 2 Requirement | Current Schema | Status |
|-------------------|----------------|--------|
| Store user symptoms | `chat_sessions.confirmed_symptoms[]` | ✅ Exists |
| Track symptom severity | `chat_sessions.answers` (JSONB) | ✅ Exists |
| Find matching diseases | `disease_symptoms` junction | ✅ Exists |
| Weight symptoms | `disease_symptoms.weight` | ✅ Exists |
| Identify hallmark symptoms | `disease_symptoms.is_hallmark` | ✅ Exists |
| Exclude red flags | `red_flags` table | ✅ Exists |
| Store case type | `chat_sessions.case_type` | ✅ Exists |

**Verdict: Database is READY for Case 2!** No schema changes needed.

---

### What Needs to Change for Production

**1. Apply Missing Indexes**

Your `002_create_indexes.sql` was never run. Apply it:

```sql
-- Run in Supabase SQL Editor
-- Copy entire contents of supabase/migrations/002_create_indexes.sql
```

**2. Add User Support (for later)**

```sql
-- When you add authentication:
ALTER TABLE chat_sessions ADD COLUMN user_id UUID REFERENCES auth.users(id);
CREATE INDEX idx_chat_sessions_user ON chat_sessions(user_id);

-- Update RLS
CREATE POLICY "users_own_sessions" ON chat_sessions
    FOR ALL USING (user_id = auth.uid());
```

**3. Add Analytics Tables (optional)**

```sql
-- For tracking popular conditions, common symptoms
CREATE TABLE analytics_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    event_type TEXT NOT NULL, -- 'session_start', 'health_issue_matched', 'recommendation_shown'
    session_id TEXT,
    health_issue_id TEXT,
    symptom_ids TEXT[],
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_analytics_type ON analytics_events(event_type);
CREATE INDEX idx_analytics_created ON analytics_events(created_at DESC);
```

---

## 3.4 ADMIN PANEL

### Current Security: NONE

```python
# Current "security" - Environment variable check
def require_admin_enabled():
    if not is_admin_enabled():
        raise HTTPException(status_code=404)  # Pretend it doesn't exist
```

**Why This Is Terrible:**
- Anyone who guesses `/admin/health-issues` can access it (if ADMIN_ENABLED=true)
- In dev mode, it's always enabled
- No audit trail of who changed what
- Medical data can be modified by anyone

### Production Admin Security

**Option 1: API Key Authentication (Simple, Good for Now)**

```python
# backend/app/core/admin_auth.py
from fastapi import Header, HTTPException
import os
import secrets

ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY")

async def require_admin_key(x_admin_key: str = Header(...)):
    if not ADMIN_API_KEY:
        raise HTTPException(500, "Admin key not configured")
    if not secrets.compare_digest(x_admin_key, ADMIN_API_KEY):
        raise HTTPException(401, "Invalid admin key")
    return True

# Usage in router
router = APIRouter(
    prefix="/admin",
    dependencies=[Depends(require_admin_key)]
)
```

**Option 2: JWT + Roles (Better for Teams)**

```python
# backend/app/core/admin_auth.py
from jose import JWTError, jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

security = HTTPBearer()

async def require_admin_role(credentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=["HS256"])
        if payload.get("role") != "admin":
            raise HTTPException(403, "Admin role required")
        return payload
    except JWTError:
        raise HTTPException(401, "Invalid token")
```

**Option 3: Supabase Auth + RLS (Best for Production)**

Use Supabase's built-in auth with custom claims:

```sql
-- In Supabase SQL Editor
-- Create admin role check
CREATE OR REPLACE FUNCTION is_admin()
RETURNS BOOLEAN AS $$
BEGIN
    RETURN (
        SELECT (raw_user_meta_data->>'role')::text = 'admin'
        FROM auth.users
        WHERE id = auth.uid()
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- RLS policy for admin tables
CREATE POLICY "admin_only" ON health_issues
    FOR ALL USING (is_admin());
```

### Decision Matrix

| Option  | Setup Time | Security | Team Support | Audit Trail |
|---------|------------|----------|--------------|-------------|
| API Key |    1 hour  | Medium   |      No      |      No     |
| JWT + Roles | 1 day | High | Yes | Possible |
| Supabase Auth | 2 days | High | Yes | Yes |

**Recommendation:** Start with API Key now (1 hour), migrate to Supabase Auth when adding user accounts.

---

## 3.5 PAYMENTS

### Options Analysis

| Provider | Pros | Cons | Best For |
|----------|------|------|----------|
| **Stripe** | Best docs, largest ecosystem | 2.9% + $0.30 | General SaaS |
| **Paddle** | Handles taxes/VAT | Higher fees | Global sales |
| **LemonSqueezy** | Simple, good for indie | Less features | Solo devs |
| **Supabase + Stripe** | Native integration | Limited | Supabase users |

**Recommendation: Stripe**

Why:
- Most tutorials/examples available
- Handles subscriptions natively
- Webhook support is excellent
- You can switch to Paddle later if needed

### Implementation Plan

```
Phase 1: Setup (1 day)
├── Create Stripe account
├── Add stripe-python to requirements
├── Create /api/v1/payments router
└── Implement webhook endpoint

Phase 2: Subscription Flow (3 days)
├── Create checkout session endpoint
├── Handle subscription.created webhook
├── Handle subscription.cancelled webhook
└── Add subscription_status to users table

Phase 3: Access Control (2 days)
├── Create middleware to check subscription
├── Add usage limits for free tier
└── Implement upgrade prompts in frontend
```

---

## 3.6 SECURITY

### Critical Fixes (Do These First)

**1. Rotate Exposed Keys (30 minutes)**

```bash
# OpenAI
# 1. Go to https://platform.openai.com/api-keys
# 2. Delete the exposed key
# 3. Create new key
# 4. Update .env with new key

# Supabase
# 1. Go to Supabase Dashboard → Settings → API
# 2. Generate new service_role key
# 3. Update .env with new key
```

**2. Remove .env from Git History (1 hour)**

```bash
# Option A: If repo is private and small team
git filter-branch --force --index-filter \
  'git rm --cached --ignore-unmatch backend/.env' \
  --prune-empty --tag-name-filter cat -- --all
git push origin --force --all

# Option B: If public or can't rewrite history
# 1. Rotate ALL keys (done above)
# 2. Add to .gitignore
# 3. Accept that old keys are compromised
```

**3. Add Security Headers (30 minutes)**

```python
# backend/app/main.py
from fastapi.middleware.trustedhost import TrustedHostMiddleware

# Add after CORS middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "yourdomain.com"]
)

# Custom security headers middleware
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
```

---

## 3.7 INFRASTRUCTURE

### Current: Local Development Only

### Production Architecture Options

**Option 1: Simple (Vercel + Railway)**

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

**Option 2: Professional (AWS/GCP)**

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

**Recommendation:** Start with Option 1 (Vercel + Railway), migrate to Option 2 when you hit scaling issues or need compliance.

---

# 4. CASE 2 IMPLEMENTATION DESIGN

## What Case 2 Does

```
User: "I feel sick, I have a headache and I'm tired"
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│ CASE 2: SYMPTOM-BASED MATCHING                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Step 1: Extract Symptoms from Input                        │
│  ─────────────────────────────────                          │
│  Use LLM to identify: [headache, fatigue/tiredness]         │
│                      │                                      │
│                      ▼                                      │
│  Step 2: Match to Known Symptoms                            │
│  ───────────────────────────────                            │
│  "headache" → sym_headache                                  │
│  "tired" → sym_fatigue (via synonyms)                       │
│                      │                                      │
│                      ▼                                      │
│  Step 3: Ask Clarifying Questions                           │
│  ────────────────────────────────                           │
│  For each matched symptom:                                  │
│  - Confirm: "Are you experiencing headaches?"               │
│  - Details: "Where is the pain? How severe?"                │
│                      │                                      │
│                      ▼                                      │
│  Step 4: Score Possible Health Issues                       │
│  ─────────────────────────────────────                      │
│  Query disease_symptoms for matches:                        │
│  - dis_migraine: score 0.85 (headache=hallmark)             │
│  - dis_flu: score 0.70 (headache + fatigue)                 │
│  - dis_common_cold: score 0.50                              │
│                      │                                      │
│                      ▼                                      │
│  Step 5: Present Possibilities (NOT Diagnosis)              │
│  ──────────────────────────────────────────────             │
│  "Based on your symptoms, this could be:"                   │
│  - Migraine (most likely based on headache pattern)         │
│  - Flu (if you also have fever)                             │
│  - Let me ask a few more questions to narrow down...        │
│                      │                                      │
│                      ▼                                      │
│  Step 6: Iterate Until Confident                            │
│  ───────────────────────────────                            │
│  Ask about distinguishing symptoms:                         │
│  - "Do you have a fever?"                                   │
│  - "Is your headache on one side?"                          │
│  - Recalculate scores after each answer                     │
│                      │                                      │
│                      ▼                                      │
│  Step 7: Provide Recommendations                            │
│  ───────────────────────────────                            │
│  Same as Case 1: products + remedies                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Database Support (Already Exists!)

**Symptom Matching Query:**
```sql
-- Find all diseases that have these symptoms
SELECT
    hi.id,
    hi.name,
    SUM(ds.weight) as total_weight,
    COUNT(CASE WHEN ds.is_hallmark THEN 1 END) as hallmark_count,
    ARRAY_AGG(s.name) as matched_symptoms
FROM health_issues hi
JOIN disease_symptoms ds ON hi.id = ds.disease_id
JOIN symptoms s ON ds.symptom_id = s.id
WHERE s.id IN ('sym_headache', 'sym_fatigue')  -- User's symptoms
GROUP BY hi.id, hi.name
ORDER BY
    hallmark_count DESC,  -- Prioritize hallmark matches
    total_weight DESC     -- Then by total weight
LIMIT 5;
```

**Distinguishing Symptom Query:**
```sql
-- Find symptoms that would distinguish between top candidates
SELECT DISTINCT s.id, s.name, s.questions
FROM symptoms s
JOIN disease_symptoms ds ON s.id = ds.symptom_id
WHERE ds.disease_id IN ('dis_migraine', 'dis_flu')  -- Top candidates
AND s.id NOT IN ('sym_headache', 'sym_fatigue')     -- Not already asked
ORDER BY ds.is_hallmark DESC, ds.weight DESC
LIMIT 3;
```

## Backend Implementation

```python
# backend/app/services/chat/case2_handler.py

class Case2Handler:
    """Handles Case 2: User doesn't know their health issue"""

    def __init__(self, store: SupabaseStore, llm: LLMService):
        self.store = store
        self.llm = llm

    async def extract_symptoms_from_input(self, user_message: str) -> list[str]:
        """Use LLM to identify symptoms mentioned in free text"""
        prompt = f"""
        Extract health symptoms from this message: "{user_message}"

        Return ONLY a JSON array of symptom keywords, e.g.:
        ["headache", "fatigue", "cough", "fever"]

        If no symptoms found, return: []
        """
        response = await self.llm.generate(prompt, temperature=0.1)
        return json.loads(response)

    async def match_symptoms_to_database(self, keywords: list[str]) -> list[dict]:
        """Match extracted keywords to known symptoms"""
        all_symptoms = await self.store.list_entities("symptoms")
        matched = []

        for symptom in all_symptoms:
            # Check name, patient_phrases, and synonyms
            searchable = [
                symptom['name'].lower(),
                *[p.lower() for p in symptom.get('patient_phrases', [])],
                *[s.lower() for s in symptom.get('synonyms', [])]
            ]

            for keyword in keywords:
                if any(keyword.lower() in s for s in searchable):
                    matched.append(symptom)
                    break

        return matched

    async def score_health_issues(
        self,
        confirmed_symptoms: list[str],
        answers: dict
    ) -> list[dict]:
        """Score health issues based on confirmed symptoms"""

        # Get disease-symptom links
        links = await self.store.read_links("disease_symptoms")

        scores = {}
        for link in links:
            if link['symptom_id'] in confirmed_symptoms:
                disease_id = link['disease_id']
                if disease_id not in scores:
                    scores[disease_id] = {
                        'weight': 0,
                        'hallmark_count': 0,
                        'matched_symptoms': []
                    }

                scores[disease_id]['weight'] += link['weight']
                if link['is_hallmark']:
                    scores[disease_id]['hallmark_count'] += 1
                scores[disease_id]['matched_symptoms'].append(link['symptom_id'])

        # Convert to sorted list
        results = []
        for disease_id, data in scores.items():
            health_issue = await self.store.read_entity("health_issues", disease_id)
            results.append({
                'id': disease_id,
                'name': health_issue['name'],
                'score': data['weight'],
                'hallmark_matches': data['hallmark_count'],
                'matched_symptoms': data['matched_symptoms'],
                'confidence': self._calculate_confidence(data, health_issue)
            })

        return sorted(results, key=lambda x: (-x['hallmark_matches'], -x['score']))

    def _calculate_confidence(self, match_data: dict, health_issue: dict) -> str:
        """Calculate confidence level for a match"""
        if match_data['hallmark_count'] >= 2:
            return 'high'
        elif match_data['weight'] >= 1.5:
            return 'medium'
        else:
            return 'low'
```

## Session State for Case 2

```python
# Case 2 session structure
session = {
    "case": 2,
    "state": "extracting_symptoms",  # New states for Case 2
    # States: extracting_symptoms → confirming_symptoms →
    #         scoring_conditions → asking_distinguishing →
    #         presenting_matches → recommendations

    "extracted_keywords": ["headache", "tired"],
    "matched_symptoms": [
        {"id": "sym_headache", "name": "Headache"},
        {"id": "sym_fatigue", "name": "Fatigue"}
    ],
    "confirmed_symptoms": ["sym_headache"],
    "denied_symptoms": ["sym_fatigue"],
    "current_symptom_index": 0,

    # Scoring
    "candidate_conditions": [
        {"id": "dis_migraine", "score": 0.85, "confidence": "high"},
        {"id": "dis_flu", "score": 0.70, "confidence": "medium"}
    ],
    "top_condition": None,  # Set when confident enough

    # Same as Case 1 for final phase
    "answers": {},
    "recommendations": []
}
```

## DB Changes Needed: NONE

The current schema supports Case 2. The key tables already have:

- `symptoms.patient_phrases[]` - Natural language symptom descriptions
- `symptoms.synonyms[]` - Alternative names for matching
- `disease_symptoms` junction with `weight` and `is_hallmark`
- `chat_sessions.case_type` - Already supports case 1 or 2

**Only code changes needed, no migrations.**

---

# 5. PRODUCTION-GRADE SOLUTIONS

## Authentication Implementation

### Why Supabase Auth (Recommended)

| Feature | DIY JWT | Auth0 | Supabase Auth |
|---------|---------|-------|---------------|
| Setup time | 1 week | 2 days | 1 day |
| Cost | Free | $23/month+ | Free (included) |
| RLS integration | Manual | Manual | Native |
| Social login | Manual | Built-in | Built-in |
| Magic links | Manual | Built-in | Built-in |

**Supabase Auth is best because:**
1. Already using Supabase for database
2. RLS policies work automatically with `auth.uid()`
3. Free tier is generous (50,000 MAU)
4. Magic link login = no password management

### Implementation

**Backend changes:**
```python
# backend/app/core/auth.py
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from supabase import create_client

security = HTTPBearer()

async def get_current_user(credentials = Depends(security)):
    """Validate Supabase JWT and return user"""
    token = credentials.credentials

    # Verify with Supabase
    supabase = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    user = supabase.auth.get_user(token)

    if not user:
        raise HTTPException(401, "Invalid token")

    return user

# Usage
@router.post("/chat/message")
async def send_msg(
    payload: ChatRequest,
    user = Depends(get_current_user)  # Now requires auth
):
    # user.id available for session tracking
    pass
```

**Frontend changes:**
```typescript
// frontend/src/lib/supabase.ts
import { createClient } from '@supabase/supabase-js'

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
)

// Login with magic link
const { error } = await supabase.auth.signInWithOtp({
  email: 'user@example.com'
})

// Get session for API calls
const { data: { session } } = await supabase.auth.getSession()
const token = session?.access_token

// Add to API calls
fetch('/api/v1/chat/message', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
})
```

---

## Rate Limiting Implementation

```python
# backend/app/core/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.middleware import SlowAPIMiddleware

# Different limits for different endpoints
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100/hour"]  # Default
)

# Custom key function for authenticated users
def get_user_id(request):
    # Use user ID if authenticated, IP if not
    user = getattr(request.state, 'user', None)
    if user:
        return f"user:{user.id}"
    return f"ip:{get_remote_address(request)}"

# backend/app/api/v1/chat.py
@router.post("/message")
@limiter.limit("20/minute", key_func=get_user_id)  # Stricter for chat
async def send_msg(request: Request, payload: ChatRequest):
    pass

@router.get("/history")
@limiter.limit("60/minute")  # Less strict for reads
async def get_history():
    pass
```

**Rate Limit Headers (good practice):**
```python
@app.middleware("http")
async def add_rate_limit_headers(request, call_next):
    response = await call_next(request)
    # These headers tell clients their limits
    response.headers["X-RateLimit-Limit"] = "20"
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Reset"] = str(reset_time)
    return response
```

---

## Session Expiration Implementation

**Problem:** Sessions never expire, memory grows forever.

```python
# backend/app/services/session_manager.py
from datetime import datetime, timedelta
from typing import Optional
import asyncio

class SessionManager:
    SESSION_TTL = timedelta(hours=24)  # Sessions expire after 24h
    CLEANUP_INTERVAL = timedelta(hours=1)  # Run cleanup hourly

    def __init__(self):
        self._cache: dict[str, dict] = {}
        self._last_accessed: dict[str, datetime] = {}

    async def get_session(self, session_id: str) -> Optional[dict]:
        # Check if expired
        if session_id in self._last_accessed:
            age = datetime.now() - self._last_accessed[session_id]
            if age > self.SESSION_TTL:
                await self.delete_session(session_id)
                return None

        # Update last accessed
        self._last_accessed[session_id] = datetime.now()

        # Return from cache or load from DB
        if session_id not in self._cache:
            self._cache[session_id] = await self._load_from_db(session_id)

        return self._cache.get(session_id)

    async def cleanup_expired(self):
        """Remove expired sessions from cache and DB"""
        now = datetime.now()
        expired = [
            sid for sid, accessed in self._last_accessed.items()
            if now - accessed > self.SESSION_TTL
        ]

        for sid in expired:
            await self.delete_session(sid)

        logger.info(f"Cleaned up {len(expired)} expired sessions")

# Start cleanup task on app startup
@app.on_event("startup")
async def start_cleanup_task():
    async def cleanup_loop():
        while True:
            await asyncio.sleep(3600)  # Every hour
            await session_manager.cleanup_expired()

    asyncio.create_task(cleanup_loop())
```

---

# 6. FEATURE IMPLEMENTATION DETAILS

## File-to-Feature Mapping

### Chat Feature

| File | Purpose | Key Functions |
|------|---------|---------------|
| `frontend/src/features/chat/api/chatApi.ts` | API calls | `sendMessage()`, `getHistory()` |
| `frontend/src/features/chat/hooks/useChat.ts` | State management | `handleSend()`, `startNewSession()` |
| `frontend/src/features/chat/components/ChatWindow.tsx` | Message display | Renders messages, handles scroll |
| `frontend/src/features/chat/components/InputBar.tsx` | User input | Enter to send, shift+enter newline |
| `frontend/src/features/chat/components/QuestionnaireCard.tsx` | Structured questions | Yes/no, scales, choices |
| `backend/app/api/v1/chat.py` | API endpoint | `send_msg()`, state machine |
| `backend/app/services/llm_service.py` | LLM calls | Caching, rephrasing |

### Admin Feature

| File | Purpose | Key Functions |
|------|---------|---------------|
| `frontend/src/features/admin/api/adminApi.ts` | CRUD API | `getHealthIssues()`, `createHealthIssue()` |
| `frontend/src/features/admin/pages/HealthIssuesPage.tsx` | Health issue CRUD | Form, table, validation |
| `frontend/src/features/admin/pages/SymptomsPage.tsx` | Symptom CRUD | Embedded question editor |
| `backend/app/admin/routes/health_issues.py` | Health issue API | Create, read, update, delete |
| `backend/app/admin/routes/symptoms.py` | Symptoms API | CRUD with questions |
| `backend/app/services/validators/referential.py` | Validation | Reference integrity checks |

---

## State Machine Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    CHAT STATE MACHINE                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────┐    User sends message    ┌─────────────────┐  │
│  │ INITIAL  │ ─────────────────────────▶│ Case Selection  │  │
│  └──────────┘                           └────────┬────────┘  │
│                                                  │           │
│                    ┌─────────────────────────────┼───────┐   │
│                    │                             │       │   │
│                    ▼                             ▼       │   │
│           ┌────────────────┐           ┌──────────────┐ │   │
│           │   CASE 1       │           │   CASE 2     │ │   │
│           │ Health Issue   │           │ Symptom      │ │   │
│           │ Matching       │           │ Extraction   │ │   │
│           └───────┬────────┘           └──────┬───────┘ │   │
│                   │                           │         │   │
│                   ▼                           ▼         │   │
│           ┌────────────────┐           ┌──────────────┐ │   │
│           │ CHECKING       │           │ CONFIRMING   │ │   │
│           │ SYMPTOMS       │           │ SYMPTOMS     │ │   │
│           │ (yes/no)       │◀──────────│              │ │   │
│           └───────┬────────┘           └──────────────┘ │   │
│                   │                                     │   │
│                   ▼                                     │   │
│           ┌────────────────┐                            │   │
│           │ ASKING         │                            │   │
│           │ FOLLOW-UPS     │                            │   │
│           │ (severity,     │                            │   │
│           │  duration)     │                            │   │
│           └───────┬────────┘                            │   │
│                   │                                     │   │
│                   ▼                                     │   │
│           ┌────────────────┐                            │   │
│           │ GENERATING     │◀───────────────────────────┘   │
│           │ RECOMMENDATIONS│                                │
│           └───────┬────────┘                                │
│                   │                                         │
│                   ▼                                         │
│           ┌────────────────┐                                │
│           │ FOLLOW-UP Q&A  │    User asks questions         │
│           │ (optional)     │◀────────────────┐              │
│           └───────┬────────┘                 │              │
│                   │                          │              │
│                   └──────────────────────────┘              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

# 7. COMPLETE FILE REFERENCE

## Backend Files (40+ files)

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                          # FastAPI app, CORS, startup hooks
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                    # Pydantic settings (SUPABASE_URL, etc.)
│   │   ├── database.py                  # Supabase client singleton
│   │   └── llm_rules.py                 # Legacy LLM config (can delete)
│   │
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── chat.py                  # POST /chat/message (1000+ lines - refactor!)
│   │       └── chat_history.py          # GET /chat/history
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── llm_service.py               # Multi-level caching LLM service
│   │   ├── storage/
│   │   │   ├── __init__.py
│   │   │   └── supabase_store.py        # Database abstraction
│   │   └── validators/
│   │       ├── __init__.py
│   │       └── referential.py           # Reference integrity validation
│   │
│   ├── admin/
│   │   ├── __init__.py
│   │   ├── router.py                    # Admin router aggregator
│   │   ├── base.py                      # Shared admin utilities
│   │   ├── utils.py                     # is_admin_enabled()
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health_issues.py         # /admin/health-issues CRUD
│   │       ├── symptoms.py              # /admin/symptoms CRUD
│   │       ├── products.py              # /admin/products CRUD
│   │       ├── remedies.py              # /admin/remedies CRUD
│   │       ├── categories.py            # /admin/categories CRUD
│   │       ├── red_flags.py             # /admin/red-flags CRUD
│   │       ├── links.py                 # /admin/links (disease-symptom)
│   │       └── lookups.py               # /admin/lookups
│   │
│   └── schemas/
│       ├── __init__.py
│       ├── chat.py                      # ChatRequest, ChatResponse models
│       ├── admin.py                     # HealthIssue, Symptom, etc.
│       ├── questionnaire.py             # EmbeddedQuestion model
│       ├── chat_history.py              # HistoryEntry model
│       ├── category.py                  # Category model
│       └── red_flag.py                  # RedFlag model
│
├── requirements.txt                     # Python dependencies
├── .env                                 # EXPOSED - rotate keys!
├── .env.example                         # Template
├── .env.development
└── .env.production
```

## Frontend Files (100+ files)

```
frontend/src/
├── main.tsx                             # React DOM entry
├── index.css                            # Global styles
│
├── app/
│   ├── App.tsx                          # Root component
│   ├── routes.tsx                       # Route definitions
│   └── providers/
│       ├── ThemeProvider.tsx            # next-themes wrapper
│       ├── ColorThemeProvider.tsx       # Green/blue color context
│       └── QueryProvider.tsx            # React Query setup
│
├── pages/
│   ├── Landing.tsx                      # Home page (/)
│   ├── Chat.tsx                         # Chat interface (/chat)
│   ├── Admin.tsx                        # Admin hub (/admin)
│   ├── Settings.tsx                     # Settings (/settings)
│   └── NotFound.tsx                     # 404
│
├── features/
│   ├── chat/
│   │   ├── api/
│   │   │   └── chatApi.ts               # sendMessage(), getHistory()
│   │   ├── hooks/
│   │   │   └── useChat.ts               # Chat state hook
│   │   ├── types.ts                     # ChatMessage, etc.
│   │   └── components/
│   │       ├── ChatWindow.tsx           # Message list + scroll
│   │       ├── InputBar.tsx             # Message input
│   │       ├── MessageBubble.tsx        # Single message
│   │       ├── QuestionnaireCard.tsx    # Structured questions
│   │       ├── CaseSelector.tsx         # Case 1/2 choice
│   │       └── ChatSidebar.tsx          # History, context
│   │
│   ├── admin/
│   │   ├── api/
│   │   │   ├── adminApi.ts              # Admin CRUD functions
│   │   │   └── adminClient.ts           # HTTP client
│   │   ├── types.ts                     # Admin types
│   │   ├── utils/
│   │   │   ├── adminAccess.ts           # isAdminEnabled()
│   │   │   ├── errorMessage.ts          # getErrorMessage()
│   │   │   └── idGenerator.ts           # generateId()
│   │   ├── components/
│   │   │   ├── AdminLayout.tsx
│   │   │   ├── LinkedSymptomsEditor.tsx # Symptom linking UI
│   │   │   └── MultiSelect.tsx          # Multi-select dropdown
│   │   └── pages/
│   │       ├── AdminLanding.tsx         # Admin hub
│   │       ├── HealthIssuesPage.tsx     # Health issues CRUD
│   │       ├── SymptomsPage.tsx         # Symptoms CRUD
│   │       ├── ProductsPage.tsx
│   │       ├── RemediesPage.tsx
│   │       ├── CategoriesPage.tsx
│   │       └── RedFlagsPage.tsx
│   │
│   ├── auth/                            # DISABLED FOR MVP
│   │   ├── api/authApi.ts
│   │   ├── hooks/useAuth.ts
│   │   └── components/
│   │       ├── LoginForm.tsx
│   │       └── SignupForm.tsx
│   │
│   ├── history/
│   │   ├── api/historyApi.ts
│   │   ├── hooks/useChatHistory.ts
│   │   └── components/
│   │       ├── HistoryList.tsx
│   │       └── HistoryItem.tsx
│   │
│   └── settings/
│       ├── api/settingsApi.ts
│       ├── hooks/useSettings.ts
│       └── components/
│           └── SettingsForm.tsx
│
├── shared/
│   ├── components/
│   │   ├── ui/                          # 60+ shadcn/ui components
│   │   ├── Navigation.tsx
│   │   ├── Card.tsx
│   │   ├── Button.tsx
│   │   ├── Modal.tsx
│   │   ├── Spinner.tsx
│   │   └── NavLink.tsx
│   ├── hooks/
│   │   ├── use-mobile.tsx
│   │   ├── use-toast.ts
│   │   └── useDebounce.ts
│   └── types/
│       └── api.ts
│
├── layouts/
│   ├── PublicShell.tsx                  # Public page layout
│   ├── SessionShell.tsx                 # Chat layout with sidebar
│   └── AdminShell.tsx                   # Admin layout
│
├── api/
│   ├── httpClient.ts                    # Fetch wrapper
│   └── config.ts                        # API_BASE_URL
│
└── theme/
    └── useTheme.ts                      # Theme hook
```

---

# 8. ACTION ITEMS & ROADMAP

## Immediate (This Week)

| Task | File(s) | Time | Priority |
|------|---------|------|----------|
| Rotate API keys | Dashboard, .env | 30 min | **CRITICAL** |
| Apply missing indexes | Supabase SQL Editor | 30 min | HIGH |
| Fix RLS policies | `004_setup_rls.sql` | 2 hours | **CRITICAL** |
| Fix function search_path | `003_create_triggers.sql` | 30 min | HIGH |
| Add rate limiting | `main.py`, new file | 2 hours | HIGH |

## Short Term (2-4 Weeks)

| Task | Effort | Priority |
|------|--------|----------|
| Implement authentication | 2-3 days | **CRITICAL** |
| Admin API key protection | 1 day | HIGH |
| Refactor chat.py | 3-5 days | MEDIUM |
| Add error boundaries | 1 day | MEDIUM |
| Implement session expiration | 1 day | HIGH |
| Add structured logging | 1 day | MEDIUM |

## Medium Term (1-2 Months)

| Task | Effort | Priority |
|------|--------|----------|
| Implement Case 2 | 1-2 weeks | MEDIUM |
| Add payment system | 1-2 weeks | MEDIUM |
| Write tests (70% coverage) | 2-3 weeks | MEDIUM |
| Production deployment | 1 week | HIGH |
| Monitoring setup (Sentry) | 2 days | MEDIUM |

## Long Term (3-6 Months)

| Task | Effort | Priority |
|------|--------|----------|
| HIPAA compliance | 4-6 weeks | Depends |
| Mobile app (React Native) | 6-8 weeks | LOW |
| Multi-language support | 2-3 weeks | LOW |
| AI model fine-tuning | 4-6 weeks | LOW |

---

## Quick Wins (Do Today)

1. **Run the indexes migration:**
   ```sql
   -- Copy contents of supabase/migrations/002_create_indexes.sql
   -- Paste in Supabase SQL Editor
   -- Click Run
   ```

2. **Fix the trigger function:**
   ```sql
   CREATE OR REPLACE FUNCTION update_updated_at_column()
   RETURNS TRIGGER
   SECURITY DEFINER
   SET search_path = public
   AS $$
   BEGIN
       NEW.updated_at = NOW();
       RETURN NEW;
   END;
   $$ language 'plpgsql';
   ```

3. **Rotate your keys** (links in Section 3.6)

4. **Add `.env` to `.gitignore`** (if not already):
   ```
   # In .gitignore
   backend/.env
   backend/.env.local
   frontend/.env.local
   ```

---

**Document Version:** 2.0
**Last Updated:** January 12, 2026
**Next Review:** After Phase 1 completion
