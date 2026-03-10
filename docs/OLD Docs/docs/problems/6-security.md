# Pillar 6: Security Problems & Solutions

**Source:** MASTER-PROJECT-ANALYSIS.md Section 3.6

---

## Critical Fixes (Do These First)

### 1. Rotate Exposed Keys (30 minutes)

**OpenAI:**
1. Go to https://platform.openai.com/api-keys
2. Delete the exposed key
3. Create new key
4. Update .env with new key

**Supabase:**
1. Go to Supabase Dashboard → Settings → API
2. Generate new service_role key
3. Update .env with new key

---

### 2. Remove .env from Git History (1 hour)

**Option A: If repo is private and small team**

```bash
git filter-branch --force --index-filter \
  'git rm --cached --ignore-unmatch backend/.env' \
  --prune-empty --tag-name-filter cat -- --all
git push origin --force --all
```

**Option B: If public or can't rewrite history**
1. Rotate ALL keys (done above)
2. Add to .gitignore
3. Accept that old keys are compromised

---

### 3. Add Security Headers (30 minutes)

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

### Backend Implementation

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

### Frontend Implementation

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

### Rate Limit Headers (good practice)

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

## Security Checklist

| Task | Status | Priority |
|------|--------|----------|
| Rotate API keys | ❌ TODO | **CRITICAL** |
| Add .env to .gitignore | ❌ TODO | **CRITICAL** |
| Add security headers | ❌ TODO | HIGH |
| Implement authentication | ❌ TODO | **CRITICAL** |
| Add rate limiting | ❌ TODO | HIGH |
| Implement session expiration | ❌ TODO | HIGH |

---

## Quick Wins (Do Today)

1. **Rotate your keys** (30 min)
2. **Add `.env` to `.gitignore`** (if not already):
   ```
   # In .gitignore
   backend/.env
   backend/.env.local
   frontend/.env.local
   ```
3. **Add security headers** (30 min)
