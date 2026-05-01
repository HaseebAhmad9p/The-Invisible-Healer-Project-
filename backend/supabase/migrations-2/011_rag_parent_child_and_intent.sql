BEGIN;

CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;

ALTER TABLE public.rag_chunks
    ADD COLUMN IF NOT EXISTS parent_source_path text;

ALTER TABLE public.rag_chunks
    ADD COLUMN IF NOT EXISTS chunk_index integer NOT NULL DEFAULT 0;

ALTER TABLE public.rag_chunks
    ADD COLUMN IF NOT EXISTS chunk_strategy text NOT NULL DEFAULT 'admin_atomic_parent';

ALTER TABLE public.rag_chunks
    ADD COLUMN IF NOT EXISTS token_estimate integer;

CREATE INDEX IF NOT EXISTS idx_rag_chunks_parent_source_path
    ON public.rag_chunks (parent_source_path);

CREATE INDEX IF NOT EXISTS idx_rag_chunks_chunk_strategy
    ON public.rag_chunks (chunk_strategy);

ALTER TABLE public.chat_sessions
    ADD COLUMN IF NOT EXISTS last_intent text;

ALTER TABLE public.chat_sessions
    ADD COLUMN IF NOT EXISTS last_intent_confidence float;

ALTER TABLE public.chat_sessions
    ADD COLUMN IF NOT EXISTS last_intent_reason text;

ALTER TABLE public.chat_sessions
    ADD COLUMN IF NOT EXISTS last_intent_evidence jsonb NOT NULL DEFAULT '[]'::jsonb;

CREATE INDEX IF NOT EXISTS idx_chat_sessions_last_intent
    ON public.chat_sessions(last_intent);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_last_intent_evidence
    ON public.chat_sessions USING gin (last_intent_evidence);

UPDATE public.chat_sessions
SET
    case_type = NULL,
    case_1_track = NULL,
    product_id = NULL,
    remedy_id = NULL,
    food_id = NULL
WHERE case_1_track IN ('product', 'remedy', 'food');

ALTER TABLE public.chat_sessions
    DROP CONSTRAINT IF EXISTS chat_sessions_case_1_track_check;

ALTER TABLE public.chat_sessions
    ADD CONSTRAINT chat_sessions_case_1_track_check
    CHECK (
        case_1_track IS NULL
        OR case_1_track IN ('health_issue', 'derived_health_issue', 'symptom')
    );

DROP FUNCTION IF EXISTS public.match_rag_chunks(extensions.vector(1536), float, int, jsonb);
DROP FUNCTION IF EXISTS public.search_rag_chunks(extensions.vector(1536), text, float, int, jsonb);

CREATE OR REPLACE FUNCTION public.match_rag_chunks(
    query_embedding extensions.vector(1536),
    match_threshold float DEFAULT 0.68,
    match_count int DEFAULT 8,
    filter jsonb DEFAULT '{}'::jsonb
)
RETURNS TABLE (
    id uuid,
    source_path text,
    source_type text,
    source_id text,
    chunk_type text,
    relation_type text,
    title text,
    content text,
    metadata jsonb,
    parent_source_path text,
    chunk_index integer,
    chunk_strategy text,
    token_estimate integer,
    similarity float
)
LANGUAGE sql
STABLE
AS $$
    SELECT
        chunks.id,
        chunks.source_path,
        chunks.source_type,
        chunks.source_id,
        chunks.chunk_type,
        chunks.relation_type,
        chunks.title,
        chunks.content,
        chunks.metadata,
        chunks.parent_source_path,
        chunks.chunk_index,
        chunks.chunk_strategy,
        chunks.token_estimate,
        1 - (chunks.embedding <=> query_embedding) AS similarity
    FROM public.rag_chunks AS chunks
    WHERE chunks.embedding IS NOT NULL
        AND chunks.visibility = COALESCE(NULLIF(filter->>'visibility', ''), 'public')
        AND (NOT filter ? 'source_type' OR chunks.source_type = filter->>'source_type')
        AND (NOT filter ? 'source_id' OR chunks.source_id = filter->>'source_id')
        AND (NOT filter ? 'chunk_type' OR chunks.chunk_type = filter->>'chunk_type')
        AND (NOT filter ? 'relation_type' OR chunks.relation_type = filter->>'relation_type')
        AND (1 - (chunks.embedding <=> query_embedding)) >= match_threshold
    ORDER BY chunks.embedding <=> query_embedding ASC
    LIMIT LEAST(GREATEST(match_count, 1), 50);
$$;

CREATE OR REPLACE FUNCTION public.search_rag_chunks(
    query_embedding extensions.vector(1536),
    query_text text DEFAULT '',
    match_threshold float DEFAULT 0.68,
    match_count int DEFAULT 8,
    filter jsonb DEFAULT '{}'::jsonb
)
RETURNS TABLE (
    id uuid,
    source_path text,
    source_type text,
    source_id text,
    chunk_type text,
    relation_type text,
    title text,
    content text,
    metadata jsonb,
    parent_source_path text,
    chunk_index integer,
    chunk_strategy text,
    token_estimate integer,
    similarity float,
    text_rank float,
    rrf_score float
)
LANGUAGE sql
STABLE
AS $$
    WITH params AS (
        SELECT
            CASE
                WHEN NULLIF(BTRIM(query_text), '') IS NULL THEN NULL::tsquery
                ELSE websearch_to_tsquery('english', query_text)
            END AS text_query
    ),
    base AS (
        SELECT chunks.*
        FROM public.rag_chunks AS chunks
        WHERE chunks.visibility = COALESCE(NULLIF(filter->>'visibility', ''), 'public')
            AND (NOT filter ? 'source_type' OR chunks.source_type = filter->>'source_type')
            AND (NOT filter ? 'source_id' OR chunks.source_id = filter->>'source_id')
            AND (NOT filter ? 'chunk_type' OR chunks.chunk_type = filter->>'chunk_type')
            AND (NOT filter ? 'relation_type' OR chunks.relation_type = filter->>'relation_type')
    ),
    vector_matches AS (
        SELECT
            base.id,
            ROW_NUMBER() OVER (ORDER BY base.embedding <=> query_embedding ASC) AS vector_position,
            1 - (base.embedding <=> query_embedding) AS similarity
        FROM base
        WHERE base.embedding IS NOT NULL
            AND (1 - (base.embedding <=> query_embedding)) >= match_threshold
        ORDER BY base.embedding <=> query_embedding ASC
        LIMIT 50
    ),
    text_matches AS (
        SELECT
            base.id,
            ROW_NUMBER() OVER (ORDER BY ts_rank_cd(base.search_tsv, params.text_query) DESC) AS text_position,
            ts_rank_cd(base.search_tsv, params.text_query) AS text_rank
        FROM base, params
        WHERE params.text_query IS NOT NULL
            AND base.search_tsv @@ params.text_query
        ORDER BY ts_rank_cd(base.search_tsv, params.text_query) DESC
        LIMIT 50
    )
    SELECT
        chunks.id,
        chunks.source_path,
        chunks.source_type,
        chunks.source_id,
        chunks.chunk_type,
        chunks.relation_type,
        chunks.title,
        chunks.content,
        chunks.metadata,
        chunks.parent_source_path,
        chunks.chunk_index,
        chunks.chunk_strategy,
        chunks.token_estimate,
        vector_matches.similarity,
        text_matches.text_rank,
        (
            COALESCE(1.0 / (60 + vector_matches.vector_position), 0.0)
            + COALESCE(1.0 / (60 + text_matches.text_position), 0.0)
        ) AS rrf_score
    FROM public.rag_chunks AS chunks
    LEFT JOIN vector_matches ON vector_matches.id = chunks.id
    LEFT JOIN text_matches ON text_matches.id = chunks.id
    WHERE vector_matches.id IS NOT NULL OR text_matches.id IS NOT NULL
    ORDER BY
        rrf_score DESC,
        vector_matches.similarity DESC NULLS LAST,
        text_matches.text_rank DESC NULLS LAST
    LIMIT LEAST(GREATEST(match_count, 1), 50);
$$;

GRANT EXECUTE ON FUNCTION public.match_rag_chunks(extensions.vector(1536), float, int, jsonb) TO service_role;
GRANT EXECUTE ON FUNCTION public.search_rag_chunks(extensions.vector(1536), text, float, int, jsonb) TO service_role;

COMMIT;
