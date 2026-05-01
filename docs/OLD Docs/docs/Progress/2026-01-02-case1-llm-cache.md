# Progress Report: January 2, 2026

## Case 1 Flow Implementation with Multi-Level LLM Cache

---

## Summary

Today we implemented the **Case 1 flow** (user knows their health issue) with a professional **4-level caching system** for LLM responses. This ensures instant responses when users interact with the chatbot.

---

## What We Built

### 1. Case Selector UI (Frontend)

**File:** `frontend/src/features/chat/components/CaseSelector.tsx`

A new component that appears when users first visit the chat. It shows two options:
- **Case 1:** "I know my health issue" (Available)
- **Case 2:** "I need help identifying" (Coming Soon - disabled)

**How it works:**
```
User visits chat → CaseSelector appears → User clicks Case 1 → Chat flow begins
```

**Changes to existing files:**
- `frontend/src/pages/Chat.tsx` - Added conditional rendering for CaseSelector
- `frontend/src/features/chat/hooks/useChat.ts` - Added `selectedCase` and `selectCase` state
- `frontend/src/features/chat/api/chatApi.ts` - Added `case` parameter to API calls

---

### 2. LLM Service with Multi-Level Cache (Backend)

**File:** `backend/app/services/llm_service.py`

A new service that handles all LLM interactions with a 4-level fallback system:

```
Level 1: Memory Cache (fastest, ~0ms)
    ↓ miss
Level 2: Database Cache (fast, ~50ms)
    ↓ miss
Level 3: OpenAI API (slow, ~1-2s)
    ↓ error
Level 4: Static Fallback (always works)
```

**Key Functions:**

| Function | Purpose |
|----------|---------|
| `rephrase_symptom_check()` | Converts "Do you have fever?" → natural language |
| `rephrase_followup_question()` | Makes follow-up questions conversational |
| `format_recommendations_intro()` | Creates personalized recommendation intros |
| `prewarm_cache()` | Pre-loads all responses on server startup |
| `get_cache_stats()` | Returns cache hit/miss statistics |

**Example:**
```python
# Before (robotic)
"Do you have Runny Nose?"

# After (natural - via LLM)
"I understand you're dealing with a Common Cold. Let me ask a few questions to help you better. Are you experiencing a runny nose?"
```

---

### 3. Cache Pre-Warming on Startup

**File:** `backend/app/main.py`

When the server starts, it automatically:
1. Loads existing cache from database to memory
2. Generates any missing cache entries via OpenAI
3. Saves new entries to both memory and database

**Terminal output on startup:**
```
INFO: [STARTUP] Supabase connected. Categories count: 5
INFO: [STARTUP] Pre-warming LLM cache...
INFO: [STARTUP] LLM cache pre-warming complete!
```

---

### 4. Database Schema Updates

**File:** `supabase/schema.sql`

Added new table for persistent cache:

```sql
CREATE TABLE llm_cache (
    id UUID PRIMARY KEY,
    cache_key TEXT UNIQUE NOT NULL,     -- MD5 hash of function + args
    cache_type TEXT NOT NULL,            -- 'symptom_check', 'followup', etc.
    response TEXT NOT NULL,              -- The cached LLM response
    health_issue_name TEXT,              -- For debugging
    symptom_name TEXT,                   -- For debugging
    hit_count INTEGER DEFAULT 0,         -- Track usage
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ               -- Optional expiry
);
```

Also added new columns to `chat_sessions`:
- `case_type` - Which case flow (1 or 2)
- `phase` - Current conversation phase
- `health_issue_id` - Selected health issue
- `symptoms_to_check` - Array of symptoms to ask about
- `confirmed_symptoms` - Symptoms user confirmed having
- `current_symptom_index` - Progress tracker

---

### 5. Sample Seed Data

**File:** `supabase/seed_case1.sql`

Added test data for Case 1:
- 5 Categories (Respiratory, Pain, Digestive, Skin, General)
- 4 Health Issues (Common Cold, Seasonal Allergies, Tension Headache, Flu)
- 10 Symptoms with questions
- 6 Products (medications)
- 5 Remedies (home treatments)
- Disease-Symptom relationships

---

## How to Test

### 1. Update Database
Run this in Supabase SQL Editor:

```sql
-- Add new columns to chat_sessions
ALTER TABLE chat_sessions
ADD COLUMN IF NOT EXISTS case_type INTEGER CHECK (case_type IN (1, 2)),
ADD COLUMN IF NOT EXISTS phase TEXT DEFAULT 'initial',
ADD COLUMN IF NOT EXISTS health_issue_id TEXT REFERENCES health_issues(id),
ADD COLUMN IF NOT EXISTS symptoms_to_check TEXT[] DEFAULT '{}',
ADD COLUMN IF NOT EXISTS confirmed_symptoms TEXT[] DEFAULT '{}',
ADD COLUMN IF NOT EXISTS current_symptom_index INTEGER DEFAULT 0;

-- Create LLM cache table
CREATE TABLE IF NOT EXISTS llm_cache (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    cache_key TEXT UNIQUE NOT NULL,
    cache_type TEXT NOT NULL,
    response TEXT NOT NULL,
    health_issue_name TEXT,
    symptom_name TEXT,
    hit_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_llm_cache_key ON llm_cache(cache_key);
```

### 2. Run Seed Data
Run the contents of `supabase/seed_case1.sql` in SQL Editor.

### 3. Start Backend
```bash
cd backend && uvicorn app.main:app --reload
```

### 4. Start Frontend
```bash
cd frontend && npm run dev
```

### 5. Test the Flow
1. Visit `http://localhost:5173`
2. Click "I know my health issue"
3. Type "cold" or "headache"
4. Answer symptom questions with yes/no
5. Receive recommendations

### 6. Check Cache Stats
Visit `http://localhost:8000/health/cache` to see:
```json
{
  "status": "ok",
  "cache": {
    "memory_hits": 15,
    "db_hits": 3,
    "llm_calls": 0,
    "fallback_used": 0,
    "errors": 0,
    "memory_cache_size": 48
  }
}
```

---

## File Changes Summary

| File | Change Type | Description |
|------|-------------|-------------|
| `backend/app/services/llm_service.py` | NEW | LLM service with 4-level cache |
| `backend/app/main.py` | MODIFIED | Added cache pre-warming on startup |
| `backend/app/api/v1/chat.py` | MODIFIED | Added LLM helper functions |
| `backend/app/schemas/chat.py` | MODIFIED | Added `case` field to ChatRequest |
| `frontend/src/features/chat/components/CaseSelector.tsx` | NEW | Case selection UI |
| `frontend/src/pages/Chat.tsx` | MODIFIED | Conditional CaseSelector rendering |
| `frontend/src/features/chat/hooks/useChat.ts` | MODIFIED | Added case selection state |
| `frontend/src/features/chat/api/chatApi.ts` | MODIFIED | Added case to API payload |
| `supabase/schema.sql` | MODIFIED | Added llm_cache table, chat_sessions columns |
| `supabase/seed_case1.sql` | NEW | Sample data for Case 1 |

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND                                 │
├─────────────────────────────────────────────────────────────────┤
│  Chat.tsx                                                        │
│    ├── CaseSelector (if no case selected)                       │
│    └── ChatWindow (after case selected)                         │
│                                                                  │
│  useChat.ts                                                      │
│    ├── selectedCase state                                       │
│    └── selectCase() → sends case to API                         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                         BACKEND                                  │
├─────────────────────────────────────────────────────────────────┤
│  main.py                                                         │
│    └── startup() → prewarm_cache()                              │
│                                                                  │
│  chat.py                                                         │
│    ├── _handle_case1() → main Case 1 logic                      │
│    ├── _format_case1_question_llm()                             │
│    ├── _get_next_symptom_question_llm()                         │
│    └── _format_case1_recommendations_llm()                      │
│                                                                  │
│  llm_service.py                                                  │
│    ├── Memory Cache (dict)                                      │
│    ├── DB Cache (llm_cache table)                               │
│    ├── OpenAI API (gpt-3.5-turbo)                               │
│    └── Static Fallback                                          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        SUPABASE                                  │
├─────────────────────────────────────────────────────────────────┤
│  Tables:                                                         │
│    ├── health_issues (cold, flu, headache, allergies)           │
│    ├── symptoms (fever, cough, runny_nose, etc.)                │
│    ├── disease_symptoms (links symptoms to health issues)       │
│    ├── products (medications)                                    │
│    ├── remedies (home treatments)                               │
│    └── llm_cache (cached LLM responses)                         │
└─────────────────────────────────────────────────────────────────┘
```

---

## Why Multi-Level Cache?

| Scenario | Without Cache | With Cache |
|----------|---------------|------------|
| First user asks about "cold" | ~2s (OpenAI call) | ~2s (generates & caches) |
| Second user asks about "cold" | ~2s (OpenAI call) | ~0ms (memory cache) |
| Server restarts | Lost all cache | ~50ms (loads from DB) |
| OpenAI is down | Error | Works (static fallback) |

---

## Next Steps

- [ ] Implement Case 2 flow (symptom analysis)
- [ ] Add more health issues and symptoms
- [ ] Add cache expiry/refresh logic
- [ ] Add analytics for cache performance
