"""Blog Posts CRUD routes."""
from __future__ import annotations

from datetime import datetime, timezone
import html as html_lib
import re
from typing import Optional

from fastapi import APIRouter, Query

from ..base import (
    build_delete_result,
    parse_entity,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_blog_post_id, generate_blog_slug
from ...schemas.admin.common import DeleteResult, Metadata
from ...schemas.admin.content import BlogPost, BlogPostPayload
from ...services.storage.supabase_store import get_supabase_store

router = APIRouter(prefix="/blog-posts", tags=["admin-blog-posts"])

store = get_supabase_store()

ENTITY_TYPE = "blog_posts"


def _parse_blog_post(raw: dict) -> BlogPost:
    return parse_entity(BlogPost, raw, "blog post")


def _get_existing_slugs() -> set[str]:
    """Get all existing blog post slugs."""
    items = store.list_entities(ENTITY_TYPE)
    return {item.get("slug") for item in items if item.get("slug")}


def _strip_html(content: str) -> str:
    if not content:
        return ""
    text = re.sub(r"<[^>]+>", " ", content)
    text = html_lib.unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _normalize_content(payload: BlogPostPayload) -> tuple[str, str, str]:
    content_md = payload.content_md or payload.content_html or ""
    content_html = payload.content_html or payload.content_md or ""
    content_text = payload.content_text or _strip_html(content_html or content_md)
    return content_md, content_html, content_text


def _estimate_reading_time(content_text: str) -> int:
    """Estimate reading time in minutes (assuming ~200 words per minute)."""
    word_count = len(content_text.split())
    return max(1, round(word_count / 200))


@router.get("", response_model=list[BlogPost])
def list_blog_posts(
    status: Optional[str] = Query(None, description="Filter by status"),
    category_id: Optional[str] = Query(None, description="Filter by category"),
    q: Optional[str] = Query(None, description="Search in title"),
) -> list[BlogPost]:
    """List all blog posts with optional filters."""
    items = store.list_entities(ENTITY_TYPE)
    results: list[BlogPost] = []

    for item in items:
        # Apply filters
        if status and item.get("status") != status:
            continue
        if category_id and item.get("category_id") != category_id:
            continue
        if q and q.lower() not in item.get("title", "").lower():
            continue

        results.append(_parse_blog_post(item))

    # Sort by created_at descending
    results.sort(key=lambda x: x.metadata.last_updated, reverse=True)
    return results


@router.get("/{entity_id}", response_model=BlogPost)
def get_blog_post(entity_id: str) -> BlogPost:
    """Get a single blog post by ID."""
    raw = store.read_entity(ENTITY_TYPE, entity_id)
    if raw is None:
        raise_not_found("Blog post")
    return _parse_blog_post(raw)


@router.post("", response_model=BlogPost, status_code=201)
def create_blog_post(payload: BlogPostPayload) -> BlogPost:
    """Create a new blog post."""
    existing_ids = store.list_entity_ids(ENTITY_TYPE)
    entity_id = payload.id or generate_blog_post_id(payload.title, existing_ids)

    if store.read_entity(ENTITY_TYPE, entity_id) is not None:
        raise_conflict("Blog post already exists", entity_id)

    # Generate or validate slug
    existing_slugs = _get_existing_slugs()
    if not payload.slug:
        payload = payload.model_copy(update={"slug": generate_blog_slug(payload.title, existing_slugs)})
    elif payload.slug in existing_slugs:
        raise_conflict(f"Slug '{payload.slug}' already exists")

    content_md, content_html, content_text = _normalize_content(payload)
    # Auto-calculate reading time if not provided
    reading_source = content_text or content_html or content_md
    reading_time = payload.reading_time_minutes or _estimate_reading_time(reading_source)

    metadata = Metadata(version=1, last_updated=datetime.now(timezone.utc))
    payload_data = payload.model_dump(exclude={"id", "reading_time_minutes"})
    payload_data.update(
        {
            "content_md": content_md,
            "content_html": content_html,
            "content_text": content_text,
        }
    )
    blog_post = BlogPost(
        id=entity_id,
        metadata=metadata,
        reading_time_minutes=reading_time,
        **payload_data,
    )

    store.create_entity(ENTITY_TYPE, entity_id, blog_post.model_dump(mode="json"))
    return blog_post


@router.put("/{entity_id}", response_model=BlogPost)
def update_blog_post(entity_id: str, payload: BlogPostPayload) -> BlogPost:
    """Update an existing blog post."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Blog post")

    if payload.id and payload.id != entity_id:
        raise_bad_request("Blog post id cannot change")

    # Validate slug uniqueness (excluding current post)
    existing_slugs = _get_existing_slugs()
    if existing.get("slug") in existing_slugs:
        existing_slugs.remove(existing.get("slug"))
    if payload.slug in existing_slugs:
        raise_conflict(f"Slug '{payload.slug}' already exists")

    current = _parse_blog_post(existing)
    if not (payload.content_md or payload.content_html or payload.content_text or payload.content_json):
        payload = payload.model_copy(
            update={
                "content_md": current.content_md,
                "content_html": getattr(current, "content_html", None),
                "content_text": getattr(current, "content_text", None),
                "content_json": getattr(current, "content_json", None),
            }
        )

    content_md, content_html, content_text = _normalize_content(payload)
    # Auto-calculate reading time if not provided
    reading_source = content_text or content_html or content_md
    reading_time = payload.reading_time_minutes or _estimate_reading_time(reading_source)

    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    payload_data = payload.model_dump(exclude={"id", "reading_time_minutes"})
    payload_data.update(
        {
            "content_md": content_md,
            "content_html": content_html,
            "content_text": content_text,
        }
    )
    blog_post = BlogPost(
        id=entity_id,
        metadata=metadata,
        reading_time_minutes=reading_time,
        **payload_data,
    )

    store.update_entity(ENTITY_TYPE, entity_id, blog_post.model_dump(mode="json"))
    return blog_post


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_blog_post(entity_id: str) -> DeleteResult:
    """Delete a blog post."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Blog post")
    store.delete_entity(ENTITY_TYPE, entity_id)
    return build_delete_result("Blog post")


@router.post("/{entity_id}/publish", response_model=BlogPost)
def publish_blog_post(entity_id: str) -> BlogPost:
    """Publish a blog post."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Blog post")

    current = _parse_blog_post(existing)
    if current.status == "published":
        raise_bad_request("Blog post is already published")

    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    blog_post = current.model_copy(update={"status": "published", "metadata": metadata})
    store.update_entity(ENTITY_TYPE, entity_id, blog_post.model_dump(mode="json"))
    return blog_post


@router.post("/{entity_id}/unpublish", response_model=BlogPost)
def unpublish_blog_post(entity_id: str) -> BlogPost:
    """Unpublish (set to draft) a blog post."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Blog post")

    current = _parse_blog_post(existing)
    if current.status == "draft":
        raise_bad_request("Blog post is already a draft")

    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    blog_post = current.model_copy(update={"status": "draft", "metadata": metadata})
    store.update_entity(ENTITY_TYPE, entity_id, blog_post.model_dump(mode="json"))
    return blog_post
