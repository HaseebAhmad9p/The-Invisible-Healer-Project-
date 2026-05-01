# Pillar 3: Database Problems & Solutions

**Source:** MASTER-PROJECT-ANALYSIS.md Section 3.3 + Section 2

---

## Current Schema Assessment

### Is It Ready for Case 2?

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

## Problem 1: RLS Policy Always True

**Tables Affected:** `chat_messages`, `chat_sessions`, `llm_cache`

### Current State (DANGEROUS)

```sql
CREATE POLICY "chat_sessions_public" ON chat_sessions
    FOR ALL USING (true) WITH CHECK (true);
-- This means: ANYONE can read/write ANY session
```

### Why This Is Bad

- User A can read User B's medical conversations
- Anyone can delete anyone's chat history
- Violates HIPAA/GDPR if you handle real medical data
- An attacker can scrape ALL user conversations

### Why It Happened

Fast development - no auth system means no way to filter by user. The `true` policy was a shortcut.

### Production Fix

**Option 1: Session-based isolation (if no user auth)**

```sql
CREATE POLICY "chat_sessions_own_session" ON chat_sessions
    FOR ALL
    USING (session_id = current_setting('app.session_id', true))
    WITH CHECK (session_id = current_setting('app.session_id', true));

-- Set session context from backend before queries:
-- await supabase.rpc('set_session_context', { session_id: 'user-session-123' })
```

**Option 2: User-based isolation (RECOMMENDED)**

```sql
ALTER TABLE chat_sessions ADD COLUMN user_id UUID REFERENCES auth.users(id);

CREATE POLICY "chat_sessions_own_user" ON chat_sessions
    FOR ALL
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());
```

**Recommendation:** Option 2 (user-based) is the production standard.

---

## Problem 2: Function Search Path Mutable

**Affected:** `update_updated_at_column` function

### Current State (vulnerable)

```sql
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();  -- NOW() could be hijacked
    RETURN NEW;
END;
$$ language 'plpgsql';
-- No search_path specified
```

### Why This Is Bad

- An attacker could create a malicious `NOW()` function in their schema
- When your trigger runs, it might call the attacker's function
- This is a SQL injection vector at the database level

### Production Fix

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

---

## Problem 3: Unindexed Foreign Keys

**Affected:** `chat_sessions.health_issue_id`

### Current State

```sql
-- chat_sessions has:
health_issue_id TEXT REFERENCES health_issues(id)
-- But NO INDEX on health_issue_id
```

### Why This Is Bad

- When you JOIN chat_sessions with health_issues, PostgreSQL does a full table scan
- At 10,000 sessions: ~100ms query time
- At 1,000,000 sessions: ~10+ seconds (app appears frozen)

### Production Fix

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

## Problem 4: Query Performance

From Supabase Performance Advisor:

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

## Problem 5: Auth Connection Management

**What the Advisor Says:**
"Using a percentage based allocation connection strategy for Auth can help to improve..."

**Why You Don't Need to Fix This Yet:**
- This matters at 1000+ concurrent users
- For MVP, the default is fine
- Revisit when you see `too many connections` errors

---

## What Needs to Change for Production

### 1. Apply Missing Indexes

Your `002_create_indexes.sql` was never run. Apply it:

```sql
-- Run in Supabase SQL Editor
-- Copy entire contents of supabase/migrations/002_create_indexes.sql
```

### 2. Add User Support (for later)

```sql
-- When you add authentication:
ALTER TABLE chat_sessions ADD COLUMN user_id UUID REFERENCES auth.users(id);
CREATE INDEX idx_chat_sessions_user ON chat_sessions(user_id);

-- Update RLS
CREATE POLICY "users_own_sessions" ON chat_sessions
    FOR ALL USING (user_id = auth.uid());
```

### 3. Add Analytics Tables (optional)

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

## Database Health Summary

| Issue | Severity | Fix Now? | Effort |
|-------|----------|----------|--------|
| RLS too permissive | **CRITICAL** | YES | 2-3 hours |
| Function search_path | HIGH | YES | 30 min |
| Missing indexes | HIGH | YES | 1 hour |
| Unused indexes | MEDIUM | Later | 1 hour |
| Auth connections | LOW | No | N/A |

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
