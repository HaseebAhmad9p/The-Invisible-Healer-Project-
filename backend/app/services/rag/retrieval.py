from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from openai import OpenAI

from ...core.config import get_settings
from ...core.database import get_supabase_client
from .chunks import RagChunk, build_existing_admin_chunks
from .indexer import DEFAULT_EMBEDDING_MODEL


@dataclass(frozen=True, slots=True)
class RagSearchResult:
    id: str
    source_path: str
    parent_source_path: str | None
    source_type: str
    source_id: str
    chunk_type: str
    relation_type: str | None
    title: str
    content: str
    metadata: dict[str, Any]
    similarity: float | None
    text_rank: float | None
    rrf_score: float | None
    chunk_index: int = 0
    chunk_strategy: str = ""
    token_estimate: int | None = None


_LOCAL_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "can",
    "do",
    "does",
    "for",
    "from",
    "how",
    "i",
    "in",
    "is",
    "it",
    "me",
    "my",
    "of",
    "on",
    "or",
    "please",
    "tell",
    "the",
    "this",
    "to",
    "what",
    "whats",
    "with",
}


def _embedding_model() -> str:
    return os.getenv("RAG_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip() or DEFAULT_EMBEDDING_MODEL


def _query_max_chars() -> int:
    try:
        return max(100, int(os.getenv("RAG_QUERY_MAX_CHARS", "2000")))
    except ValueError:
        return 2000


def _embed_query(question: str, model: str) -> list[float]:
    settings = get_settings()
    if not settings.OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is required for RAG retrieval.")
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    cleaned = " ".join((question or "").split())[:_query_max_chars()]
    response = client.embeddings.create(model=model, input=cleaned)
    return list(response.data[0].embedding)


def _result_score(result: RagSearchResult) -> float:
    if result.rrf_score is not None:
        return float(result.rrf_score)
    if result.similarity is not None:
        return float(result.similarity)
    if result.text_rank is not None:
        return float(result.text_rank)
    return 0.0


def _normalize_search_text(value: object) -> str:
    chars: list[str] = []
    for char in str(value or "").lower():
        chars.append(char if (char.isalnum() or char.isspace()) else " ")
    return " ".join("".join(chars).split())


def _search_tokens(value: object) -> list[str]:
    normalized = _normalize_search_text(value)
    return [word for word in normalized.split() if len(word) > 1 and word not in _LOCAL_STOPWORDS]


def _matches_filter(chunk: RagChunk, filter_metadata: dict[str, Any] | None) -> bool:
    if not filter_metadata:
        return chunk.visibility == "public"
    visibility = str(filter_metadata.get("visibility") or "public")
    if chunk.visibility != visibility:
        return False
    for key in ("source_type", "source_id", "chunk_type", "relation_type"):
        expected = filter_metadata.get(key)
        if expected is not None and str(getattr(chunk, key) or "") != str(expected):
            return False
    return True


def _local_score(query: str, chunk: RagChunk) -> float:
    query_tokens = _search_tokens(query)
    if not query_tokens:
        return 0.0

    key_phrase = " ".join(query_tokens)
    title = _normalize_search_text(chunk.title)
    content = _normalize_search_text(chunk.content)
    source_id = _normalize_search_text(chunk.source_id)
    chunk_type = _normalize_search_text(chunk.chunk_type)
    title_words = set(title.split())
    content_words = set(content.split())
    source_words = set(source_id.split())

    score = 0.0
    if key_phrase and key_phrase in title:
        score += 12.0
    if key_phrase and key_phrase in content:
        score += 7.0
    if key_phrase and key_phrase in source_id:
        score += 5.0

    matched = 0
    for token in query_tokens:
        token_score = 0.0
        if token in title_words:
            token_score += 3.0
        if token in source_words:
            token_score += 2.0
        if token in content_words:
            token_score += 1.0
        if token in chunk_type:
            token_score += 0.5
        if token_score > 0:
            matched += 1
            score += token_score

    if not matched and not score:
        return 0.0
    if matched == len(query_tokens):
        score += 4.0
    if chunk.chunk_type == "entity_content":
        score += 1.0
    if chunk.chunk_strategy == "admin_atomic_parent":
        score += 0.5

    return score


@lru_cache(maxsize=1)
def _local_chunks() -> tuple[RagChunk, ...]:
    return tuple(build_existing_admin_chunks())


def _chunk_to_result(chunk: RagChunk, score: float) -> RagSearchResult:
    return RagSearchResult(
        id=chunk.content_hash[:32],
        source_path=chunk.source_path,
        parent_source_path=chunk.parent_source_path,
        source_type=chunk.source_type,
        source_id=chunk.source_id,
        chunk_type=chunk.chunk_type,
        relation_type=chunk.relation_type,
        title=chunk.title,
        content=chunk.content,
        metadata=chunk.metadata,
        similarity=min(score / 30.0, 1.0),
        text_rank=score,
        rrf_score=score,
        chunk_index=chunk.chunk_index,
        chunk_strategy=chunk.chunk_strategy,
        token_estimate=chunk.token_estimate,
    )


def search_local_rag_chunks(
    queries: list[str],
    *,
    match_count: int = 10,
    filter_metadata: dict[str, Any] | None = None,
) -> list[RagSearchResult]:
    scored: dict[str, tuple[RagChunk, float]] = {}
    for query in queries:
        cleaned = " ".join((query or "").split())
        if not cleaned:
            continue
        for chunk in _local_chunks():
            if not _matches_filter(chunk, filter_metadata):
                continue
            score = _local_score(cleaned, chunk)
            if score <= 0:
                continue
            current = scored.get(chunk.source_path)
            if current is None or score > current[1]:
                scored[chunk.source_path] = (chunk, score)

    results = [_chunk_to_result(chunk, score) for chunk, score in scored.values()]
    return _collapse_parent_results(results, match_count)


def _collapse_parent_results(results: list[RagSearchResult], limit: int) -> list[RagSearchResult]:
    seen: set[str] = set()
    collapsed: list[RagSearchResult] = []
    for result in sorted(results, key=_result_score, reverse=True):
        parent_key = result.parent_source_path or result.source_path
        if parent_key in seen:
            continue
        seen.add(parent_key)
        collapsed.append(result)
        if len(collapsed) >= limit:
            break
    return collapsed


def search_rag_chunks(
    question: str,
    *,
    match_count: int = 8,
    match_threshold: float = 0.68,
    filter_metadata: dict[str, Any] | None = None,
    collapse_parent: bool = True,
) -> list[RagSearchResult]:
    cleaned = " ".join((question or "").split())
    if not cleaned:
        return []

    model = _embedding_model()
    embedding = _embed_query(cleaned, model)
    response = get_supabase_client().rpc(
        "search_rag_chunks",
        {
            "query_embedding": embedding,
            "query_text": cleaned,
            "match_threshold": match_threshold,
            "match_count": match_count,
            "filter": filter_metadata or {"visibility": "public"},
        },
    ).execute()

    results: list[RagSearchResult] = []
    for row in response.data or []:
        if not isinstance(row, dict):
            continue
        results.append(
            RagSearchResult(
                id=str(row.get("id") or ""),
                source_path=str(row.get("source_path") or ""),
                parent_source_path=str(row.get("parent_source_path") or "") or None,
                source_type=str(row.get("source_type") or ""),
                source_id=str(row.get("source_id") or ""),
                chunk_type=str(row.get("chunk_type") or ""),
                relation_type=row.get("relation_type"),
                title=str(row.get("title") or ""),
                content=str(row.get("content") or ""),
                metadata=row.get("metadata") if isinstance(row.get("metadata"), dict) else {},
                similarity=row.get("similarity"),
                text_rank=row.get("text_rank"),
                rrf_score=row.get("rrf_score"),
                chunk_index=int(row.get("chunk_index") or 0),
                chunk_strategy=str(row.get("chunk_strategy") or ""),
                token_estimate=row.get("token_estimate"),
            )
        )
    if collapse_parent:
        return _collapse_parent_results(results, match_count)
    return results[:match_count]


def search_rag_chunks_multi_query(
    queries: list[str],
    *,
    match_count: int = 10,
    match_threshold: float = 0.55,
    filter_metadata: dict[str, Any] | None = None,
) -> list[RagSearchResult]:
    by_path: dict[str, RagSearchResult] = {}
    for query in queries:
        cleaned = " ".join((query or "").split())
        if not cleaned:
            continue
        try:
            results = search_rag_chunks(
                cleaned,
                match_count=max(match_count, 12),
                match_threshold=match_threshold,
                filter_metadata=filter_metadata,
                collapse_parent=False,
            )
        except Exception:
            results = []
        for result in results:
            current = by_path.get(result.source_path)
            if current is None or _result_score(result) > _result_score(current):
                by_path[result.source_path] = result
    collapsed = _collapse_parent_results(list(by_path.values()), match_count)
    if collapsed:
        return collapsed
    return search_local_rag_chunks(queries, match_count=match_count, filter_metadata=filter_metadata)
