# 13-02 SUMMARY - RAG Q&A Service

## Completed

- Added backend RAG answer service with:
  - history-aware standalone query rewrite
  - query planning with multiple search queries
  - query embeddings
  - hybrid Supabase retrieval through `search_rag_chunks`
  - parent/child result collapsing
  - grounded answer generation from retrieved chunks
  - source citations returned to the chatbot API
- Added safe fallback behavior when the vector table/RPC is not ready.
- Admin chunks are preserved as parent chunks.
- Long admin chunks also produce retrieval-only child chunks for better recall.
- RAG indexing cleanup no longer uses regex.

## Verification

- `python3 -m compileall backend/app/api/v1/chat.py backend/app/services/chat backend/app/services/rag backend/app/schemas/chat.py` passed.
- `python3 backend/scripts/sync_rag_chunks.py --dry-run --no-embeddings` collected 196 chunks.
- Latest dry-run after parent/child changes was blocked by local Supabase DNS resolution and collected 0 because datasets could not load.

## Remaining External Step

- Apply the Supabase RAG migration plus the additive parent/child migration, then run live embedding sync without `--dry-run`.
