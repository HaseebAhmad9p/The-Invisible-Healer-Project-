# The Invisible Healer - Project Issues

## Critical Issues

### 1. Hardcoded API Keys (SECURITY)
**Location:** `backend/app/core/config.py`, `.env`

**Problem:** Supabase and OpenAI API keys are exposed in source code.

```python
# backend/app/core/config.py
SUPABASE_URL: str = "https://sodlpjbkpfivhzzvozfr.supabase.co"
SUPABASE_KEY: str = "sb_publishable_cXZ2DkbGalOEBH6Rc8maIA_BFyoPQXO"
```

**Fix:** Move all secrets to environment variables, add `.env` to `.gitignore`.

---

### 2. Question Schema Mismatch
**Location:** `backend/app/api/v1/chat.py` vs database

**Problem:** Code expects questions to have specific fields but no validation ensures data matches.

Code expects:
- `question.get("text", "")`
- `question.get("type", "free_text")`
- `question.get("options", [])`
- `question.get("units", "")`
- `question.get("id", f"q{question_idx}")`

**Fix:** Ensure all questions inserted into `symptoms.questions` JSONB follow the `EmbeddedQuestion` schema.

---

## High Priority Issues

### 3. Dead Link Cleanup Code
**Location:** `backend/app/admin/base.py` (lines 138-148)

**Problem:** References non-existent JSON files:
- `symptom_questions.json`
- `symptom_red_flags.json`
- `symptom_remedies.json`
- `symptom_products.json`

```python
SYMPTOM_LINK_CLEANUP = [
    ("symptom_questions.json", "symptom_id"),  # DOESN'T EXIST
    ("symptom_red_flags.json", "symptom_id"),  # DOESN'T EXIST
    ("symptom_remedies.json", "symptom_id"),   # DOESN'T EXIST
    ("symptom_products.json", "symptom_id"),   # DOESN'T EXIST
]
```

**Fix:** Remove or update these references. Links are now handled via:
- `disease_symptoms` table
- `linked_symptoms` JSONB in products/remedies/red_flags

---

### 4. Unused `questions` Table
**Location:** `supabase/schema.sql` (lines 119-133)

**Problem:** Legacy table that is no longer used. Questions are now embedded in `symptoms.questions` JSONB field.

**Fix:** Remove from schema.sql and drop from database.

---

### 5. Orphan `symptom_questions` Table
**Location:** Supabase database

**Problem:** Table exists in database but:
- Not defined in `schema.sql`
- Not referenced in any code

**Fix:** Drop table from database.

---

## Medium Priority Issues

### 6. Missing Database Indexes
**Location:** `supabase/schema.sql`

**Problem:** Missing indexes for common query patterns:
- `symptoms.category_id`
- `products.category_id`
- `health_issues.category_id`
- `disease_symptoms.symptom_id`

**Fix:** Add indexes:
```sql
CREATE INDEX IF NOT EXISTS idx_symptoms_category ON symptoms(category_id);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_health_issues_category ON health_issues(category_id);
CREATE INDEX IF NOT EXISTS idx_disease_symptoms_symptom ON disease_symptoms(symptom_id);
```

---

### 7. Thread-Unsafe Session Cache
**Location:** `backend/app/api/v1/chat.py` (line 30)

**Problem:** `_session_cache` dict is not thread-safe. Concurrent requests can cause data corruption.

```python
_session_cache: dict[str, dict] = {}  # NOT THREAD-SAFE
```

**Fix:** Use `threading.Lock()` or switch to Redis for session storage.

---

### 8. Inconsistent Error Logging
**Location:** Multiple files

**Problem:** Uses `print()` instead of `logger` for error messages:
- `chat.py` lines 230, 262, 493, 756, 802, 831
- `llm_service.py` throughout

**Fix:** Replace all `print()` with `logger.error()` or `logger.warning()`.

---

## Low Priority Issues

### 9. No Database Reconnection Logic
**Location:** `backend/app/core/database.py`

**Problem:** Uses `@lru_cache()` for connection. If Supabase is unavailable at startup, the cached connection stays broken forever.

```python
@lru_cache()
def get_supabase_client() -> Client:
    settings = get_settings()
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
```

**Fix:** Add connection retry logic or health check endpoint.

---

## Tables to Clean Up

| Table | Status | Action |
|-------|--------|--------|
| `questions` | Unused (legacy) | DROP |
| `symptom_questions` | Orphaned | DROP |

---

## Summary

| Severity | Count |
|----------|-------|
| Critical | 2 |
| High | 3 |
| Medium | 3 |
| Low | 1 |

---

*Generated: 2026-01-06*
