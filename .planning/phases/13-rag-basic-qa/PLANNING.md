# Phase 13 Planning - RAG Basic Q&A + Intent-Gated Guided Care

## Objective

Add a production-grade basic question-answering system for chatbot library/admin data without disturbing the existing guided health issue, symptom, derived health issue, and post-recommendation follow-up flows.

The core change is an intent-gated architecture:
- basic questions use RAG over existing admin chunks
- guided care flows start only when intent is treatment/assessment/recommendation or when the user explicitly clicks a guided-care action
- existing admin-authored chunks remain the atomic retrieval units for phase one

## Architecture Decision

Use `LLM intent router + Supabase pgvector RAG + hybrid retrieval`.

Do not use regex as the main router. Keep deterministic checks only for:
- active session continuation
- explicit UI actions
- emergency/red-flag safety
- reset/start-over commands
- exact IDs and stable entity references

Use embeddings for retrieval, not for intent. The machine-learning retrieval method is vector similarity search, implemented with pgvector and an HNSW approximate-nearest-neighbor index.

## Chunking Decision

Use existing admin chunks as atomic chunks.

Phase one does not re-split content with character, document, or agentic splitters. The existing admin chunks already represent meaningful health issue, symptom, product, remedy, food, and relationship documentation.

Only add re-chunking later if measurement shows specific chunks are too large, too vague, or frequently retrieved incorrectly.

## Milestones

### 13-01 - Vector Foundation + Existing Chunk Index

Create the database and backend foundation for RAG:
- enable `pgvector`
- add `rag_chunks`
- add HNSW vector index
- add full-text index
- add RPC functions for vector and hybrid retrieval
- add backend chunk indexer that copies current admin chunks into `rag_chunks`
- embed only changed chunks by content hash

### 13-02 - RAG Q&A Service

Add a backend service that:
- creates query embeddings
- retrieves candidate chunks
- uses vector + full-text hybrid search
- reranks/merges results
- generates grounded answers from chunks only
- returns citations and a guided-care CTA

### 13-03 - Intent Router Before Flow Dispatcher

Add a structured LLM intent router before current flow dispatch:
- `basic_qa`
- `start_guided_health_issue_flow`
- `start_symptom_flow`
- `continue_existing_flow`
- `post_recommendation_followup`
- `emergency_or_red_flag`
- `clarify`

Basic entity mentions must not start guided flows unless the user asks for assessment, treatment, cure, recommendations, or clicks the CTA.

### 13-04 - Chat UI CTA + Verification

Update chatbot UI so basic answers can show:
- `Start guided care plan`
- `Ask a follow-up`
- citations/source hints where useful

Verify common questions:
- "What is diabetes?"
- "What is weight gain?"
- "What does this product do?"
- "How does this symptom relate to this product?"
- "I have diabetes and want recommendations"
- "I have chest pain and shortness of breath"

## Success Criteria

- Basic Q&A answers do not trigger guided flows.
- Existing guided flows still work unchanged.
- Existing admin chunks are retrievable by semantic search.
- Retrieval is fast enough for local development and scalable with HNSW.
- Answers are grounded in retrieved chunks and avoid unsupported medical claims.
- Emergency/red-flag handling remains deterministic and conservative.

## Security Checks

### Attack Surface
- New backend retrieval functions and optional chat paths increase anonymous chat compute cost.
- No new public admin writes are exposed.

### Auth + Authorization
- Public chatbot retrieval can only read curated published/admin-approved chunk content.
- Admin-only content must not be indexed for public chatbot use unless explicitly marked public.

### Input/Output Safety
- User questions are untrusted input and must be length-limited.
- RAG answers must not render raw admin HTML directly in chat.
- Stored chunk content must be treated as untrusted when rendered.

### Secrets + Configuration
- OpenAI and Supabase service keys remain backend-only.
- Frontend receives no service-role keys.
- Embedding model and thresholds are config-driven.

### Abuse + Availability
- Embedding and RAG endpoints need rate limits.
- Retrieval must cap `match_count`, context tokens, and user input length.
- Indexer must skip unchanged chunks using content hashes.

### Blast Radius + Observability
- If RAG retrieval fails, guided flows must remain available.
- Log intent, retrieval counts, and chunk IDs, not PHI or full user messages.
