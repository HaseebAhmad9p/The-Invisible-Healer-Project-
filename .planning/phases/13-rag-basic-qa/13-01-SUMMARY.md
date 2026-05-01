# 13-01 SUMMARY - Vector Foundation + Existing Chunk Index

## Completed

- Added `035_create_rag_chunks.sql`.
- Added `rag_chunks` vector schema with:
  - `pgvector` extension
  - HNSW cosine vector index
  - full-text GIN index
  - metadata/source indexes
  - service-role-only RLS policy
  - `match_rag_chunks` vector RPC
  - `search_rag_chunks` hybrid vector/full-text RPC using RRF-style scoring
- Added backend RAG chunk builder:
  - indexes existing admin chunks as atomic units
  - does not re-split chunks
  - includes entity, health issue, symptom, product, remedy, food, and relationship chunks
- Added idempotent chunk sync script:
  - uses content hashes
  - skips unchanged chunks
  - can dry-run without embeddings
  - can delete stale rows when requested
- Added backend retrieval skeleton for later RAG Q&A service.

## Validation

- `python3 -m compileall app scripts/sync_rag_chunks.py` passed.
- `python3 scripts/sync_rag_chunks.py --dry-run --no-embeddings` passed.
- Dry-run collected `196` existing admin chunks.

## Pending External Step

- Apply `backend/supabase/migrations/035_create_rag_chunks.sql` to Supabase before running the live sync script.
- This environment does not currently have `supabase` CLI or `psql`, so applying the migration needs Supabase Dashboard SQL editor, Supabase CLI credentials, or a Postgres connection string.

## Security Notes

- No frontend service-role secrets added.
- No chat routing behavior changed.
- New vector table is RLS-enabled and service-role-only.
- Chunk sync logs counts only, not chunk content or user messages.
