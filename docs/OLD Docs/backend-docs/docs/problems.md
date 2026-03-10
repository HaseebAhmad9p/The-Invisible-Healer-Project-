# Pillar 2: Backend Problems & Solutions

**Source:** MASTER-PROJECT-ANALYSIS.md Section 3.2

---

## What's Good

- FastAPI is the right choice (async, fast, auto-docs)
- LLM caching is well-designed
- Pydantic validation catches bad input

---

## Problem 1: chat.py is 1000+ Lines

### Why This Happened

Fast iteration during MVP. All logic in one file for quick changes.

### Why It's Bad

- Hard to test individual functions
- Merge conflicts in team development
- Finding bugs is like finding needle in haystack
- No separation of concerns

### Production Refactor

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

### How To Refactor Without Breaking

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

## Problem 2: No Rate Limiting

### Current State

```python
# Anyone can call this unlimited times
@router.post("/message")
async def send_msg(payload: ChatRequest):
    # Process message
    # Call OpenAI (costs money)
    pass
```

### Why This Is Dangerous

- Attacker writes script: `while true; do curl -X POST /chat/message; done`
- Your OpenAI bill: $10,000+
- Your server: crashes from memory exhaustion

### Production Fix Options

| Option | Pros | Cons | Best For |
|--------|------|------|----------|
| **slowapi** (Python) | Simple, in-process | Single server only | MVP |
| **Redis + rate limit** | Distributed, fast | Extra infrastructure | Production |
| **Cloudflare/API Gateway** | Zero code, DDoS protection | Costs money | Enterprise |

### Implementation (slowapi - Recommended for Now)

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

### Why slowapi over alternatives

- Built for FastAPI
- No Redis required (uses in-memory by default)
- Can upgrade to Redis later without code changes
- Battle-tested library

---

## Problem 3: Using print() instead of logging

### Current State

```python
# CURRENT (bad)
print(f"[SEARCH ERROR] {e}")  # Goes nowhere in production
```

### Why print() is Bad

- No log levels (can't filter errors from info)
- No timestamps
- No structured data for log aggregation
- Lost in containerized environments

### Production Fix

```python
# PRODUCTION (good)
import logging
logger = logging.getLogger(__name__)
logger.error(f"Health issue search failed", exc_info=True, extra={
    "query": query,
    "session_id": session_id
})
```

### Production Logging Setup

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

## Action Items

| Task | Effort | Priority |
|------|--------|----------|
| Add rate limiting (slowapi) | 2 hours | HIGH |
| Replace print() with logging | 1 day | MEDIUM |
| Refactor chat.py | 3-5 days | MEDIUM |
