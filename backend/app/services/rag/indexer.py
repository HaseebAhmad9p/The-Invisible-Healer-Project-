from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from openai import OpenAI
from postgrest.exceptions import APIError

from ...core.config import get_settings
from ...core.database import get_supabase_client
from .chunks import RagChunk, build_existing_admin_chunks

DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"
DEFAULT_EMBEDDING_BATCH_SIZE = 48


@dataclass(frozen=True, slots=True)
class RagIndexResult:
    collected: int
    upserted: int
    embedded: int
    skipped_unchanged: int
    deleted_stale: int
    dry_run: bool


def _embedding_model() -> str:
    return os.getenv("RAG_EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL).strip() or DEFAULT_EMBEDDING_MODEL


def _embedding_max_chars() -> int:
    try:
        return max(1000, int(os.getenv("RAG_EMBEDDING_MAX_CHARS", "20000")))
    except ValueError:
        return 20000


def _embedding_batch_size() -> int:
    try:
        configured = int(os.getenv("RAG_EMBEDDING_BATCH_SIZE", str(DEFAULT_EMBEDDING_BATCH_SIZE)))
        return max(1, min(configured, 128))
    except ValueError:
        return DEFAULT_EMBEDDING_BATCH_SIZE


def _fetch_existing_hashes() -> dict[str, dict[str, Any]]:
    client = get_supabase_client()
    rows: list[dict[str, Any]] = []
    start = 0
    page_size = 1000
    while True:
        response = (
            client.table("rag_chunks")
            .select("source_path,content_hash,embedding_model,embedding_updated_at")
            .range(start, start + page_size - 1)
            .execute()
        )
        batch = response.data or []
        rows.extend(batch)
        if len(batch) < page_size:
            break
        start += page_size
    return {str(row.get("source_path")): row for row in rows if row.get("source_path")}


def _assert_rag_schema_ready() -> None:
    client = get_supabase_client()
    try:
        (
            client.table("rag_chunks")
            .select("source_path,parent_source_path,chunk_index,chunk_strategy,token_estimate")
            .limit(1)
            .execute()
        )
    except APIError as exc:
        message = str(getattr(exc, "message", "") or exc)
        if "chunk_index" in message or "parent_source_path" in message or "chunk_strategy" in message:
            raise RuntimeError(
                "Supabase rag_chunks is missing the parent/child RAG columns in the PostgREST schema cache. "
                "Run migrations-2/011_rag_parent_child_and_intent.sql, then run migrations-2/012_reload_postgrest_schema.sql. "
                "After that, rerun: python3 backend/scripts/sync_rag_chunks.py --delete-stale"
            ) from exc
        raise


def _embed_chunks(chunks: list[RagChunk], model: str) -> dict[str, list[float]]:
    settings = get_settings()
    if not settings.OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is required to embed RAG chunks.")

    openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
    max_chars = _embedding_max_chars()
    batch_size = _embedding_batch_size()
    embeddings: dict[str, list[float]] = {}

    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        response = openai_client.embeddings.create(
            model=model,
            input=[chunk.embedding_input(max_chars=max_chars) for chunk in batch],
        )
        for chunk, item in zip(batch, response.data):
            embeddings[chunk.source_path] = list(item.embedding)

    return embeddings


def sync_rag_chunks(
    *,
    embed: bool = True,
    dry_run: bool = False,
    delete_stale: bool = False,
) -> RagIndexResult:
    chunks = build_existing_admin_chunks()
    if not dry_run:
        _assert_rag_schema_ready()
    existing = {} if dry_run else _fetch_existing_hashes()
    model = _embedding_model()

    changed: list[RagChunk] = []
    skipped = 0
    for chunk in chunks:
        existing_row = existing.get(chunk.source_path)
        if (
            existing_row
            and existing_row.get("content_hash") == chunk.content_hash
            and (not embed or (existing_row.get("embedding_model") == model
                               and existing_row.get("embedding_updated_at")))
        ):
            skipped += 1
            continue
        changed.append(chunk)

    if dry_run:
        return RagIndexResult(
            collected=len(chunks),
            upserted=len(changed),
            embedded=len(changed) if embed else 0,
            skipped_unchanged=skipped,
            deleted_stale=0,
            dry_run=True,
        )

    embeddings = _embed_chunks(changed, model) if embed and changed else {}
    now = datetime.now(timezone.utc).isoformat()
    client = get_supabase_client()

    upserted = 0
    for chunk in changed:
        row = chunk.to_row()
        row["embedding_model"] = model if embed else None
        if embed:
            row["embedding"] = embeddings.get(chunk.source_path)
            row["embedding_updated_at"] = now if row["embedding"] else None
        else:
            # A changed document must never retain an embedding of its old text.
            row["embedding"] = None
            row["embedding_updated_at"] = None
        client.table("rag_chunks").upsert(row, on_conflict="source_path").execute()
        upserted += 1

    deleted = 0
    if delete_stale:
        current_paths = {chunk.source_path for chunk in chunks}
        stale_paths = [path for path in existing if path not in current_paths]
        for path in stale_paths:
            client.table("rag_chunks").delete().eq("source_path", path).execute()
            deleted += 1

    return RagIndexResult(
        collected=len(chunks),
        upserted=upserted,
        embedded=len(embeddings),
        skipped_unchanged=skipped,
        deleted_stale=deleted,
        dry_run=False,
    )
