"""Videos CRUD routes."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Query

from ..base import (
    build_delete_result,
    parse_entity,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_video_id, generate_video_slug
from ...schemas.admin.common import DeleteResult, Metadata
from ...schemas.admin.content import Video, VideoPayload
from ...services.storage.supabase_store import get_supabase_store

router = APIRouter(prefix="/videos", tags=["admin-videos"])

store = get_supabase_store()

ENTITY_TYPE = "videos"


def _parse_video(raw: dict) -> Video:
    return parse_entity(Video, raw, "video")


def _get_existing_slugs() -> set[str]:
    """Get all existing video slugs."""
    items = store.list_entities(ENTITY_TYPE)
    return {item.get("slug") for item in items if item.get("slug")}


def _derive_embed_url(source_type: str, source_url: str) -> Optional[str]:
    """Derive embed URL from source URL for YouTube/Vimeo."""
    if source_type == "youtube":
        # Extract video ID from various YouTube URL formats
        patterns = [
            r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]{11})",
        ]
        for pattern in patterns:
            match = re.search(pattern, source_url)
            if match:
                video_id = match.group(1)
                return f"https://www.youtube.com/embed/{video_id}"
    elif source_type == "vimeo":
        # Extract video ID from Vimeo URL
        match = re.search(r"vimeo\.com/(?:video/)?(\d+)", source_url)
        if match:
            video_id = match.group(1)
            return f"https://player.vimeo.com/video/{video_id}"

    return None


def _derive_thumbnail_url(source_type: str, source_url: str) -> Optional[str]:
    """Derive thumbnail URL for YouTube videos."""
    if source_type == "youtube":
        match = re.search(r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]{11})", source_url)
        if match:
            video_id = match.group(1)
            return f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
    return None


@router.get("", response_model=list[Video])
def list_videos(
    status: Optional[str] = Query(None, description="Filter by status"),
    category_id: Optional[str] = Query(None, description="Filter by category"),
    source_type: Optional[str] = Query(None, description="Filter by source type"),
    q: Optional[str] = Query(None, description="Search in title"),
) -> list[Video]:
    """List all videos with optional filters."""
    items = store.list_entities(ENTITY_TYPE)
    results: list[Video] = []

    for item in items:
        # Apply filters
        if status and item.get("status") != status:
            continue
        if category_id and item.get("category_id") != category_id:
            continue
        if source_type and item.get("source_type") != source_type:
            continue
        if q and q.lower() not in item.get("title", "").lower():
            continue

        results.append(_parse_video(item))

    # Sort by created_at descending
    results.sort(key=lambda x: x.metadata.last_updated, reverse=True)
    return results


@router.get("/{entity_id}", response_model=Video)
def get_video(entity_id: str) -> Video:
    """Get a single video by ID."""
    raw = store.read_entity(ENTITY_TYPE, entity_id)
    if raw is None:
        raise_not_found("Video")
    return _parse_video(raw)


@router.post("", response_model=Video, status_code=201)
def create_video(payload: VideoPayload) -> Video:
    """Create a new video."""
    existing_ids = store.list_entity_ids(ENTITY_TYPE)
    entity_id = payload.id or generate_video_id(payload.title, existing_ids)

    if store.read_entity(ENTITY_TYPE, entity_id) is not None:
        raise_conflict("Video already exists", entity_id)

    # Generate or validate slug
    existing_slugs = _get_existing_slugs()
    if not payload.slug:
        payload = payload.model_copy(update={"slug": generate_video_slug(payload.title, existing_slugs)})
    elif payload.slug in existing_slugs:
        raise_conflict(f"Slug '{payload.slug}' already exists")

    # Auto-derive embed URL if not provided
    embed_url = payload.embed_url or _derive_embed_url(payload.source_type, payload.source_url)

    # Auto-derive thumbnail URL if not provided (YouTube only)
    thumbnail_url = payload.thumbnail_url or _derive_thumbnail_url(payload.source_type, payload.source_url)

    metadata = Metadata(version=1, last_updated=datetime.now(timezone.utc))
    video = Video(
        id=entity_id,
        metadata=metadata,
        embed_url=embed_url,
        thumbnail_url=thumbnail_url,
        **payload.model_dump(exclude={"id", "embed_url", "thumbnail_url"}),
    )

    store.create_entity(ENTITY_TYPE, entity_id, video.model_dump(mode="json"))
    return video


@router.put("/{entity_id}", response_model=Video)
def update_video(entity_id: str, payload: VideoPayload) -> Video:
    """Update an existing video."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Video")

    if payload.id and payload.id != entity_id:
        raise_bad_request("Video id cannot change")

    # Validate slug uniqueness (excluding current video)
    existing_slugs = _get_existing_slugs()
    if existing.get("slug") in existing_slugs:
        existing_slugs.remove(existing.get("slug"))
    if payload.slug in existing_slugs:
        raise_conflict(f"Slug '{payload.slug}' already exists")

    # Auto-derive embed URL if not provided
    embed_url = payload.embed_url or _derive_embed_url(payload.source_type, payload.source_url)

    # Auto-derive thumbnail URL if not provided (YouTube only)
    thumbnail_url = payload.thumbnail_url or _derive_thumbnail_url(payload.source_type, payload.source_url)

    current = _parse_video(existing)
    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    video = Video(
        id=entity_id,
        metadata=metadata,
        embed_url=embed_url,
        thumbnail_url=thumbnail_url,
        **payload.model_dump(exclude={"id", "embed_url", "thumbnail_url"}),
    )

    store.update_entity(ENTITY_TYPE, entity_id, video.model_dump(mode="json"))
    return video


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_video(entity_id: str) -> DeleteResult:
    """Delete a video."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Video")
    store.delete_entity(ENTITY_TYPE, entity_id)
    return build_delete_result("Video")


@router.post("/{entity_id}/publish", response_model=Video)
def publish_video(entity_id: str) -> Video:
    """Publish a video."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Video")

    current = _parse_video(existing)
    if current.status == "published":
        raise_bad_request("Video is already published")

    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    video = current.model_copy(update={"status": "published", "metadata": metadata})
    store.update_entity(ENTITY_TYPE, entity_id, video.model_dump(mode="json"))
    return video


@router.post("/{entity_id}/unpublish", response_model=Video)
def unpublish_video(entity_id: str) -> Video:
    """Unpublish (set to draft) a video."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Video")

    current = _parse_video(existing)
    if current.status == "draft":
        raise_bad_request("Video is already a draft")

    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    video = current.model_copy(update={"status": "draft", "metadata": metadata})
    store.update_entity(ENTITY_TYPE, entity_id, video.model_dump(mode="json"))
    return video
