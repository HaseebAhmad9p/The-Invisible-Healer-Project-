# Storage Folder

This folder contains the backend persistence abstraction for Supabase.

## Main file

- `supabase_store.py`: the central read and write adapter for entities, links, chat sessions, and chat messages

## What this folder owns

- table name mapping
- converting between DB rows and app payload shapes
- read and write helpers for all major entity types
- link-table replacement helpers
- chat session persistence
- cache invalidation after writes

## How this folder works

1. Routers or services call the store instead of raw Supabase code.
2. Orchestrated entity reads are routed through the orchestrator when possible.
3. Non-orchestrated reads go directly to Supabase.
4. Writes go directly to Supabase tables.
5. After writes, the matching orchestrator dataset cache is invalidated.

## Why this folder matters

It is the bridge between business logic and the database, and it keeps cache-aware reads and write-side invalidation in one place.
