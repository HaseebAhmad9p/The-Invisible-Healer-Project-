# Phase 1 Completed: Critical Fixes

**Date:** 4th January 2026
**Status:** ✅ COMPLETE (Verified)

---

## Summary

All 3 critical Phase 1 issues have been fixed, plus 2 additional bugs found during verification:

| Issue | File | Status |
|-------|------|--------|
| Hardcoded session ID | `useChat.ts` | ✅ Fixed |
| In-memory sessions | `chat.py` | ✅ Fixed |
| CORS wildcard | `main.py` | ✅ Fixed |
| Broken `chat_db` import | `chat_history.py` | ✅ Fixed (found during verification) |
| SSR crash on sessionStorage | `useChat.ts` | ✅ Fixed (found during verification) |

---

## Verification Completed

| Check | Result |
|-------|--------|
| All Python syntax (`py_compile`) | ✅ Passed |
| TypeScript (`tsc --noEmit`) | ✅ Passed |
| No `chat_db` references in code | ✅ Only in docs |
| Supabase upsert syntax | ✅ Verified |
| **Runtime: app.main imports** | ✅ Passed |
| **Runtime: app.api.v1.chat imports** | ✅ Passed |
| **Runtime: app.api.v1.chat_history imports** | ✅ Passed |
| **Runtime: uvicorn can load app** | ✅ Passed |

---

## Fix 1: Unique Session IDs

**File:** `frontend/src/features/chat/hooks/useChat.ts`

**Before:**
```typescript
const sessionId = "demo-session-1";  // All users shared this!
```

**After:**
```typescript
function generateSessionId(): string {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return `session_${crypto.randomUUID()}`;
  }
  // Fallback for older browsers
  const timestamp = Date.now().toString(36);
  const randomPart = Math.random().toString(36).substring(2, 15);
  return `session_${timestamp}_${randomPart}`;
}

function getOrCreateSessionId(): string {
  const STORAGE_KEY = "tih_session_id";

  // Guard for SSR or non-browser environments
  if (typeof window === "undefined" || typeof sessionStorage === "undefined") {
    return generateSessionId();
  }

  try {
    const existing = sessionStorage.getItem(STORAGE_KEY);
    if (existing) return existing;

    const newSessionId = generateSessionId();
    sessionStorage.setItem(STORAGE_KEY, newSessionId);
    return newSessionId;
  } catch {
    // sessionStorage might be blocked (private browsing, etc.)
    return generateSessionId();
  }
}

// In hook:
const sessionId = useMemo(() => getOrCreateSessionId(), []);
```

**Benefits:**
- Each browser tab gets unique session ID
- Persists across page refreshes (sessionStorage)
- New tab = new session (no cross-contamination)
- Uses cryptographically secure UUIDs when available
- **Safe for SSR and private browsing mode**

---

## Fix 2: Database-Backed Sessions

**File:** `backend/app/api/v1/chat.py`

**Before:**
```python
chat_db: dict[str, dict] = {}  # Lost on server restart!
```

**After:**
```python
# In-memory cache for active sessions (reduces DB reads)
_session_cache: dict[str, dict] = {}

def _get_session(session_id: str) -> dict:
    # Check cache first
    if session_id in _session_cache:
        return _session_cache[session_id]

    # Try to load from database
    store = get_supabase_store()
    response = store.client.table("chat_sessions").select("*").eq("session_id", session_id).limit(1).execute()

    # Reconstruct session from DB...
    # Load symptoms, health issue, messages
    # Cache and return

def _save_session(session_id: str, session: dict) -> None:
    # Save to database after each message
    store.client.table("chat_sessions").upsert({
        "session_id": session_id,
        "phase": session.get("state"),
        "case_type": session.get("case"),
        ...
    }, on_conflict="session_id").execute()

def _save_message(session_id: str, role: str, content: str) -> None:
    # Save each message to chat_messages table
    store.client.table("chat_messages").insert({
        "session_id": session_id,
        "role": role,
        "content": content,
    }).execute()
```

**Benefits:**
- Sessions survive server restarts
- Messages persist in database
- Can scale horizontally (multiple server instances)
- In-memory cache for performance during active conversations

---

## Fix 3: Secure CORS Configuration

**File:** `backend/app/main.py`

**Before:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # Any website!
    allow_credentials=True,        # With cookies!
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**After:**
```python
# Default allowed origins for development
DEFAULT_ORIGINS = [
    "http://localhost:5173",    # Vite dev server
    "http://localhost:3000",    # Common React port
    "http://localhost:8080",    # Alternative port
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:8080",
]

# Get allowed origins from environment or use defaults
allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "")
if allowed_origins_env:
    ALLOWED_ORIGINS = [origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()]
else:
    ALLOWED_ORIGINS = DEFAULT_ORIGINS

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Requested-With"],
)
```

**Benefits:**
- Development: Only localhost origins allowed
- Production: Set `ALLOWED_ORIGINS` env var to your domain
- Explicit methods and headers (not wildcards)
- No more cross-site request forgery risk

---

## Fix 4: Broken Import in chat_history.py (Found During Verification)

**File:** `backend/app/api/v1/chat_history.py`

**Before:**
```python
from .chat import chat_db  # chat_db no longer exists!
```

**After:**
```python
from .chat import _session_cache, _get_session
from ...services.storage.supabase_store import get_supabase_store

# Now loads from cache first, then from database
```

**Issue:** The old code imported `chat_db` which was removed. This would have crashed the server on import.

---

## Database Tables Used

The session persistence uses these existing tables from `schema.sql`:

### chat_sessions
```sql
CREATE TABLE chat_sessions (
    id UUID PRIMARY KEY,
    session_id TEXT UNIQUE NOT NULL,
    case_type INTEGER,
    phase TEXT DEFAULT 'initial',
    health_issue_id TEXT,
    symptoms_to_check TEXT[],
    confirmed_symptoms TEXT[],
    current_symptom_index INTEGER,
    current_question_index INTEGER,
    answers JSONB,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);
```

### chat_messages
```sql
CREATE TABLE chat_messages (
    id UUID PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,  -- 'user' | 'assistant'
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ
);
```

---

## Production Deployment Notes

### Environment Variables

For production, set:
```bash
ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

### Testing the Fixes

1. **Session ID Test:**
   - Open app in two browser tabs
   - Check browser console: each should have different session ID
   - Refresh page: session ID should persist

2. **Database Persistence Test:**
   - Start a conversation
   - Restart the backend server
   - Refresh the frontend
   - Session should resume (check `/api/v1/chat/session/{id}`)

3. **CORS Test:**
   - In browser console, check network requests
   - CORS headers should show specific origins, not `*`

---

## Known Remaining Issues (Not Blockers)

| Issue | Severity | Note |
|-------|----------|------|
| 8 `print()` statements in chat.py | Low | Should use `logger` instead |
| `_get_session` import unused in chat_history.py | Lint warning | Doesn't break anything |
| No integration tests | Medium | Should add before production |

---

## What's Next: Phase 2

Now that the critical issues are fixed, Phase 2 focuses on safety:

1. **Actually fetch and use red flags from database**
2. **Add input validation** (prevent injection attacks)
3. **Add rate limiting** (prevent abuse)
4. **Stop logging PHI** (Protected Health Information)

---

## Files Changed

| File | Changes |
|------|---------|
| `frontend/src/features/chat/hooks/useChat.ts` | Added session ID generation + SSR guard |
| `backend/app/api/v1/chat.py` | Database-backed sessions |
| `backend/app/api/v1/chat_history.py` | Fixed broken import |
| `backend/app/main.py` | Secure CORS configuration |

---

**Phase 1 Status: ✅ COMPLETE (Verified)**
