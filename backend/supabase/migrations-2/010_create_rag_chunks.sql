BEGIN;

CREATE SCHEMA IF NOT EXISTS extensions;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;

CREATE TABLE IF NOT EXISTS public.rag_chunks (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    source_path text NOT NULL UNIQUE,
    source_type text NOT NULL,
    source_id text NOT NULL,
    chunk_type text NOT NULL,
    relation_type text,
    title text NOT NULL,
    content text NOT NULL,
    content_hash text NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    visibility text NOT NULL DEFAULT 'public'
        CHECK (visibility IN ('public', 'admin')),
    parent_source_path text,
    chunk_index integer NOT NULL DEFAULT 0,
    chunk_strategy text NOT NULL DEFAULT 'admin_atomic_parent',
    token_estimate integer,
    embedding_model text,
    embedding extensions.vector(1536),
    embedding_updated_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    search_tsv tsvector GENERATED ALWAYS AS (
        to_tsvector('english', COALESCE(title, '') || ' ' || COALESCE(content, ''))
    ) STORED
);

CREATE INDEX IF NOT EXISTS idx_rag_chunks_source
    ON public.rag_chunks (source_type, source_id, chunk_type);

CREATE INDEX IF NOT EXISTS idx_rag_chunks_visibility
    ON public.rag_chunks (visibility);

CREATE INDEX IF NOT EXISTS idx_rag_chunks_content_hash
    ON public.rag_chunks (content_hash);

CREATE INDEX IF NOT EXISTS idx_rag_chunks_parent_source_path
    ON public.rag_chunks (parent_source_path);

CREATE INDEX IF NOT EXISTS idx_rag_chunks_chunk_strategy
    ON public.rag_chunks (chunk_strategy);

CREATE INDEX IF NOT EXISTS idx_rag_chunks_metadata
    ON public.rag_chunks USING gin (metadata);

CREATE INDEX IF NOT EXISTS idx_rag_chunks_search_tsv
    ON public.rag_chunks USING gin (search_tsv);

CREATE INDEX IF NOT EXISTS idx_rag_chunks_embedding_hnsw
    ON public.rag_chunks
    USING hnsw (embedding extensions.vector_cosine_ops)
    WHERE embedding IS NOT NULL;

DROP TRIGGER IF EXISTS trg_rag_chunks_set_updated_at ON public.rag_chunks;
CREATE TRIGGER trg_rag_chunks_set_updated_at
    BEFORE UPDATE ON public.rag_chunks
    FOR EACH ROW
    EXECUTE FUNCTION public.set_row_updated_at();

ALTER TABLE public.rag_chunks ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS rag_chunks_service_role_all ON public.rag_chunks;
CREATE POLICY rag_chunks_service_role_all
    ON public.rag_chunks
    FOR ALL
    TO service_role
    USING (true)
    WITH CHECK (true);

REVOKE ALL ON public.rag_chunks FROM anon, authenticated;
GRANT ALL ON public.rag_chunks TO service_role;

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
