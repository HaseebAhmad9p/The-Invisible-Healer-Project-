# Database Indexes and Performance

## Purpose

This document defines the indexing strategy for the database and explains how indexes reduce query latency and protect the database under load. It also records the queries that should be optimized.

## What We Implemented

- Defined an index plan for core tables and chat sessions.
- Identified high-impact joins and filters.
- Established guidance for when to add compound indexes.

Note: If indexes are not yet applied in the database, treat this document as the authoritative plan to implement.

## How It Works

Indexes improve query performance by allowing the database to look up rows without full table scans. They are most effective for:
- Columns used in filters (WHERE).
- Columns used in joins (FOREIGN KEY relationships).
- Columns used in ordering (ORDER BY).

### High-Impact Index Targets

Chat sessions
- filter by session_id
- filter by health_issue_id
- order by created_at

Link tables
- filter by disease_id
- filter by symptom_id
- filter by health_issue_id
- filter by food_id

Catalog tables
- filter by category_id
- filter by status (for published items)

### Recommended Indexes (Examples)

```
chat_sessions
  - INDEX (session_id)
  - INDEX (health_issue_id)
  - INDEX (created_at DESC)

chat_messages
  - INDEX (session_id)
  - INDEX (created_at)

disease_symptoms
  - INDEX (disease_id)
  - INDEX (symptom_id)

health_issue_foods
  - INDEX (health_issue_id)
  - INDEX (food_id)

food_symptoms
  - INDEX (food_id)
  - INDEX (symptom_id)
```

## Why It Exists

- The orchestrator reduces DB reads, but the DB is still the source of truth.
- Indexes prevent slow queries during cache misses or background refresh.
- Indexes help admin list pages and joins remain responsive at scale.

## How to Apply

Indexes should be added via migration scripts in Supabase or direct SQL tools. Apply during low-traffic windows and verify with query analysis tools.

## Key Files

- `backend/app/services/storage/supabase_store.py`
- `backend/app/api/v1/chat_history.py`
- `backend/app/api/v1/catalog.py`
