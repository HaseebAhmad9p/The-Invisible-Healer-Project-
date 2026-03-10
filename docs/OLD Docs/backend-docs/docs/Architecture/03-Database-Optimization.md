# Database Optimization - A Beginner's Guide

## Why Optimize the Database?

Even with caching, some requests will hit the database. When they do, we want the database to respond as fast as possible.

### Real-World Analogy

Think of a database like a **library**:
- Without optimization: Searching through every book to find information
- With optimization: Using the card catalog, organized shelves, and helpful librarians

---

## Key Optimization Techniques

```
┌─────────────────────────────────────────────────────────────┐
│              DATABASE OPTIMIZATION TOOLKIT                  │
├─────────────────────────────────────────────────────────────┤
│  1. Indexes          - Quick lookups (card catalog)         │
│  2. Connection Pool  - Reuse connections (revolving door)   │
│  3. Materialized Views - Pre-computed results               │
│  4. Query Optimization - Efficient SQL                      │
│  5. Read Replicas    - Multiple copies for reading          │
└─────────────────────────────────────────────────────────────┘
```

---

## 1. Database Indexes

### What Is an Index?

An **index** is like a book's index - it helps you find things quickly without reading every page.

### Real-World Analogy

**Without index:** Finding "Diabetes" in a medical textbook by reading every page (1000 pages × 2 mins = 33 hours)

**With index:** Looking up "Diabetes" in the back index, going directly to page 342 (30 seconds)

### How It Works

```
WITHOUT INDEX:
┌─────────────────────────────────────┐
│ health_issues table (10,000 rows)  │
├─────────────────────────────────────┤
│ id=1, name="Acne"                  │ ← Check
│ id=2, name="Allergies"             │ ← Check
│ id=3, name="Anemia"                │ ← Check
│ ...                                │ ← Check all
│ id=4521, name="Diabetes"           │ ← FOUND!
│ ...                                │
│ id=10000, name="Zika"              │
└─────────────────────────────────────┘
Must check 4,521 rows to find "Diabetes"
Time: ~50ms


WITH INDEX on 'name' column:
┌─────────────────────┐      ┌─────────────────────────────────┐
│ Index (sorted)      │      │ health_issues table             │
├─────────────────────┤      ├─────────────────────────────────┤
│ "Acne" → row 1      │      │ id=1, name="Acne"              │
│ "Allergies" → row 2 │      │ id=2, name="Allergies"         │
│ "Anemia" → row 3    │      │ ...                            │
│ ...                 │ ───► │ id=4521, name="Diabetes"       │
│ "Diabetes" → row    │      │ ...                            │
│  4521               │      └─────────────────────────────────┘
│ ...                 │
└─────────────────────┘
Binary search through sorted index
Time: ~1ms (50x faster!)
```

### Creating Indexes

```sql
-- Create index on health_issues name column
CREATE INDEX idx_health_issues_name ON health_issues(name);

-- Create index on symptoms name column
CREATE INDEX idx_symptoms_name ON symptoms(name);

-- Create index on junction table foreign keys
CREATE INDEX idx_his_health_issue_id ON health_issue_symptoms(health_issue_id);
CREATE INDEX idx_his_symptom_id ON health_issue_symptoms(symptom_id);
```

### When to Create Indexes

| Create Index When | Don't Create When |
|-------------------|-------------------|
| Column used in WHERE clauses | Column rarely searched |
| Column used in JOIN conditions | Table has few rows (<1000) |
| Column used in ORDER BY | Column values change frequently |
| High-traffic queries | Already too many indexes |

### Index Trade-offs

```
PROS:
✓ Much faster SELECT queries
✓ Faster JOINs
✓ Faster sorting

CONS:
✗ Slower INSERT/UPDATE/DELETE (index must update)
✗ Uses extra disk space
✗ Too many indexes = diminishing returns
```

---

## 2. Connection Pooling

### What Is It?

**Connection pooling** reuses database connections instead of creating new ones for each request.

### Real-World Analogy

**Without pooling:** Every customer gets a new dedicated phone line installed (takes 5 minutes each)

**With pooling:** Office has 10 phone lines, customers use available lines, hang up when done (instant)

### The Problem

```
Creating a database connection:
1. Open network socket           → 10ms
2. TCP handshake                 → 5ms
3. SSL/TLS handshake            → 20ms
4. Database authentication       → 15ms
5. Connection ready              → Total: 50ms

For 1000 requests without pooling:
1000 × 50ms = 50 seconds just connecting!
```

### The Solution

```
Connection Pool:
┌─────────────────────────────────────────────────────────────┐
│                      APPLICATION                             │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              CONNECTION POOL                         │    │
│  │  ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐                │    │
│  │  │Conn│ │Conn│ │Conn│ │Conn│ │Conn│  (5 pre-made)  │    │
│  │  │ 1  │ │ 2  │ │ 3  │ │ 4  │ │ 5  │                │    │
│  │  └────┘ └────┘ └────┘ └────┘ └────┘                │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                       DATABASE                               │
└─────────────────────────────────────────────────────────────┘

Request 1: Borrow Conn 1, use it, return it
Request 2: Borrow Conn 2, use it, return it
Request 3: Borrow Conn 1 (already returned), use it, return it
...
```

### Implementation in Python

```python
# Using SQLAlchemy with connection pooling
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    "postgresql://user:pass@localhost/db",
    poolclass=QueuePool,
    pool_size=5,           # Keep 5 connections ready
    max_overflow=10,       # Allow up to 10 extra during peak
    pool_timeout=30,       # Wait 30s for connection before error
    pool_recycle=1800,     # Recreate connections after 30 min
)

# Using asyncpg (async) with pooling
import asyncpg

pool = await asyncpg.create_pool(
    "postgresql://user:pass@localhost/db",
    min_size=5,            # Minimum connections
    max_size=20,           # Maximum connections
)

# Use connection from pool
async with pool.acquire() as conn:
    result = await conn.fetch("SELECT * FROM health_issues")
# Connection automatically returned to pool
```

### Pool Size Guidelines

| Application Size | Pool Size | Max Overflow |
|------------------|-----------|--------------|
| Small (< 100 users) | 5 | 5 |
| Medium (100-1000 users) | 10 | 20 |
| Large (1000+ users) | 20 | 50 |

**Rule of thumb:** `pool_size = (number_of_cpu_cores * 2) + 1`

---

## 3. Materialized Views

### What Is It?

A **materialized view** is a pre-computed query result stored as a table.

### Real-World Analogy

**Regular View:** A recipe that tells you how to make a dish (computed each time)

**Materialized View:** A pre-made frozen meal ready to serve (computed once, stored)

### The Problem with Junction Tables

```sql
-- This query runs every time someone asks about diabetes
SELECT
    h.name as health_issue,
    h.description,
    array_agg(DISTINCT s.name) as symptoms,
    array_agg(DISTINCT r.name) as remedies,
    array_agg(DISTINCT p.name) as products
FROM health_issues h
LEFT JOIN health_issue_symptoms hs ON h.id = hs.health_issue_id
LEFT JOIN symptoms s ON hs.symptom_id = s.id
LEFT JOIN remedy_health_issues rhi ON h.id = rhi.health_issue_id
LEFT JOIN remedies r ON rhi.remedy_id = r.id
LEFT JOIN product_health_issues phi ON h.id = phi.health_issue_id
LEFT JOIN products p ON phi.product_id = p.id
WHERE h.name = 'Diabetes'
GROUP BY h.id;

-- 5 JOINs! Takes 100-200ms each time
```

### The Solution: Materialized View

```sql
-- Create materialized view (pre-compute everything)
CREATE MATERIALIZED VIEW health_data_complete AS
SELECT
    h.id,
    h.name as health_issue,
    h.description,
    array_agg(DISTINCT s.name) as symptoms,
    array_agg(DISTINCT r.name) as remedies,
    array_agg(DISTINCT p.name) as products
FROM health_issues h
LEFT JOIN health_issue_symptoms hs ON h.id = hs.health_issue_id
LEFT JOIN symptoms s ON hs.symptom_id = s.id
LEFT JOIN remedy_health_issues rhi ON h.id = rhi.health_issue_id
LEFT JOIN remedies r ON rhi.remedy_id = r.id
LEFT JOIN product_health_issues phi ON h.id = phi.health_issue_id
LEFT JOIN products p ON phi.product_id = p.id
GROUP BY h.id;

-- Create index on the materialized view
CREATE INDEX idx_health_data_name ON health_data_complete(health_issue);

-- Now queries are simple and fast!
SELECT * FROM health_data_complete WHERE health_issue = 'Diabetes';
-- No JOINs! Takes 1-5ms
```

### Refreshing Materialized Views

Data in materialized views can become stale. Refresh when data changes:

```sql
-- Manual refresh (locks the view during refresh)
REFRESH MATERIALIZED VIEW health_data_complete;

-- Concurrent refresh (no locking, needs unique index)
REFRESH MATERIALIZED VIEW CONCURRENTLY health_data_complete;
```

### When to Use Materialized Views

| Use When | Don't Use When |
|----------|----------------|
| Complex JOINs run frequently | Data changes constantly |
| Data changes infrequently | Real-time data needed |
| Read-heavy workload | Storage is limited |
| Performance is critical | Simple queries |

### Refresh Strategy

```python
# Option 1: Refresh on schedule (e.g., every hour)
import schedule

def refresh_views():
    db.execute("REFRESH MATERIALIZED VIEW CONCURRENTLY health_data_complete")

schedule.every(1).hours.do(refresh_views)

# Option 2: Refresh when admin updates data
@app.post("/admin/health-issues")
async def update_health_issue(data):
    # Update the database
    await db.execute("UPDATE health_issues SET ...")

    # Trigger refresh
    await db.execute("REFRESH MATERIALIZED VIEW CONCURRENTLY health_data_complete")

    return {"status": "updated"}
```

---

## 4. Query Optimization

### What Is It?

Writing SQL queries that run efficiently.

### Bad vs Good Queries

```sql
-- BAD: SELECT * (fetches all columns)
SELECT * FROM health_issues WHERE name = 'Diabetes';

-- GOOD: Select only needed columns
SELECT id, name, description FROM health_issues WHERE name = 'Diabetes';


-- BAD: N+1 Query Problem
-- First query
SELECT id FROM health_issues;
-- Then for EACH health issue (N more queries!)
SELECT * FROM symptoms WHERE health_issue_id = 1;
SELECT * FROM symptoms WHERE health_issue_id = 2;
SELECT * FROM symptoms WHERE health_issue_id = 3;
-- ... 100 more queries

-- GOOD: Single JOIN query
SELECT h.id, h.name, s.name as symptom
FROM health_issues h
JOIN health_issue_symptoms hs ON h.id = hs.health_issue_id
JOIN symptoms s ON hs.symptom_id = s.id;


-- BAD: Using functions on indexed columns
SELECT * FROM health_issues WHERE LOWER(name) = 'diabetes';
-- Index on 'name' won't be used!

-- GOOD: Store data in consistent case, or create functional index
SELECT * FROM health_issues WHERE name = 'Diabetes';
-- Or: CREATE INDEX idx_name_lower ON health_issues(LOWER(name));


-- BAD: Using OR with different columns
SELECT * FROM health_issues
WHERE name = 'Diabetes' OR category_id = 5;

-- GOOD: Use UNION instead
SELECT * FROM health_issues WHERE name = 'Diabetes'
UNION
SELECT * FROM health_issues WHERE category_id = 5;
```

### EXPLAIN ANALYZE

Use this to see how PostgreSQL executes your query:

```sql
EXPLAIN ANALYZE
SELECT h.name, s.name
FROM health_issues h
JOIN health_issue_symptoms hs ON h.id = hs.health_issue_id
JOIN symptoms s ON hs.symptom_id = s.id
WHERE h.name = 'Diabetes';

-- Output shows:
-- - Execution time
-- - Which indexes were used
-- - How many rows scanned
-- - Cost estimates
```

---

## 5. Read Replicas

### What Is It?

**Read replicas** are copies of your database that handle read queries, while the main database handles writes.

### Real-World Analogy

**Without replicas:** One librarian helps everyone (reading AND returning books)

**With replicas:** Multiple librarians help readers, one handles returns

### How It Works

```
┌─────────────────────────────────────────────────────────────┐
│                        WRITE REQUESTS                        │
│                  (INSERT, UPDATE, DELETE)                    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  PRIMARY (Main) │
                    │    Database     │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │   Replication│              │
              ▼              ▼              ▼
        ┌──────────┐  ┌──────────┐  ┌──────────┐
        │ Replica  │  │ Replica  │  │ Replica  │
        │    1     │  │    2     │  │    3     │
        └────┬─────┘  └────┬─────┘  └────┬─────┘
             │             │             │
             └─────────────┼─────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                        READ REQUESTS                         │
│                         (SELECT)                             │
└─────────────────────────────────────────────────────────────┘
```

### Benefits

| Benefit | Explanation |
|---------|-------------|
| 3x read capacity | 3 replicas = 3x more read queries |
| Better availability | If one fails, others still work |
| Geographic distribution | Replica near users = faster |
| Backup | Replicas serve as live backups |

### Implementation

```python
# Route reads to replica, writes to primary
from sqlalchemy import create_engine

primary_db = create_engine("postgresql://user:pass@primary-host/db")
replica_db = create_engine("postgresql://user:pass@replica-host/db")

def get_health_issue(name):
    # Use replica for reads
    with replica_db.connect() as conn:
        return conn.execute(
            "SELECT * FROM health_issues WHERE name = %s", name
        ).fetchone()

def update_health_issue(id, data):
    # Use primary for writes
    with primary_db.connect() as conn:
        conn.execute(
            "UPDATE health_issues SET name = %s WHERE id = %s",
            data['name'], id
        )
```

### Supabase Read Replicas

If using Supabase (like your project):

```python
# Supabase connection strings
SUPABASE_PRIMARY = "postgresql://...@db.xxx.supabase.co:5432/postgres"
SUPABASE_REPLICA = "postgresql://...@db.xxx.supabase.co:5432/postgres?options=-c%20default_transaction_read_only%3Don"

# Note: Supabase Pro plan required for read replicas
```

---

## Optimization Summary for Our Project

### Recommended Setup for 1 Million Users

```
┌─────────────────────────────────────────────────────────────┐
│                    OPTIMIZATION CHECKLIST                    │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. INDEXES (Do First!)                                     │
│     □ health_issues(name)                                   │
│     □ symptoms(name)                                        │
│     □ All junction table foreign keys                       │
│                                                             │
│  2. CONNECTION POOLING                                      │
│     □ Pool size: 10-20 connections                          │
│     □ Max overflow: 30                                      │
│                                                             │
│  3. MATERIALIZED VIEW                                       │
│     □ Create health_data_complete view                      │
│     □ Refresh every 1 hour or on admin update               │
│                                                             │
│  4. CACHING (See 02-Caching-Architecture.md)               │
│     □ L1: Memory cache for hot data                         │
│     □ L2: Redis for shared data                             │
│     □ Pre-warm cache on startup                             │
│                                                             │
│  5. READ REPLICAS (If needed)                               │
│     □ Route reads to replica                                │
│     □ Route writes to primary                               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Expected Performance Improvement

| Without Optimization | With Optimization |
|---------------------|-------------------|
| 100-200ms per query | 1-5ms per query |
| 500 queries/second | 50,000+ queries/second |
| Database overwhelmed at 10K users | Handles 1M+ users |

---

## Quick Reference: SQL Commands

```sql
-- Create indexes
CREATE INDEX idx_name ON table_name(column_name);

-- Check existing indexes
SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'health_issues';

-- Create materialized view
CREATE MATERIALIZED VIEW view_name AS SELECT ...;

-- Refresh materialized view
REFRESH MATERIALIZED VIEW CONCURRENTLY view_name;

-- Analyze query performance
EXPLAIN ANALYZE SELECT ...;

-- Check table statistics
SELECT relname, n_live_tup, n_dead_tup
FROM pg_stat_user_tables
WHERE relname = 'health_issues';
```

---

## Summary

| Technique | What It Does | Impact |
|-----------|--------------|--------|
| Indexes | Quick lookups | 10-50x faster searches |
| Connection Pool | Reuse connections | Eliminates connection overhead |
| Materialized Views | Pre-computed JOINs | 20-100x faster complex queries |
| Query Optimization | Efficient SQL | 2-10x faster queries |
| Read Replicas | Distribute reads | 2-5x more capacity |

**Priority Order:**
1. Indexes (easiest, biggest impact)
2. Connection pooling (usually built-in)
3. Caching (L1 + L2)
4. Materialized views (for complex queries)
5. Read replicas (for massive scale)

---

## Next Steps

You've completed the architecture documentation! Review:
1. [01-Junction-Tables.md](./01-Junction-Tables.md) - Database relationships
2. [02-Caching-Architecture.md](./02-Caching-Architecture.md) - Speed up reads
3. This document - Optimize the database itself
