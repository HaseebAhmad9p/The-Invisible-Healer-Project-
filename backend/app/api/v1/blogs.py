from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ...orchestrator import get_orchestrator

router = APIRouter(tags=["blogs"])
logger = logging.getLogger(__name__)


class BlogSummary(BaseModel):
    id: str
    slug: str
    title: str
    excerpt: Optional[str] = None
    cover_image_url: Optional[str] = None
    reading_time_minutes: Optional[int] = None
    updated_at: Optional[str] = None
    category_id: Optional[str] = None
    category_name: Optional[str] = None


class BlogDetail(BlogSummary):
    content_html: Optional[str] = None
    content_text: Optional[str] = None


def _matches_query(query: str, post: dict) -> bool:
    haystack = " ".join(
        [
            post.get("title") or "",
            post.get("excerpt") or "",
            post.get("seo_title") or "",
            post.get("seo_description") or "",
        ]
    ).lower()
    return query in haystack


@router.get("/blogs", response_model=list[BlogSummary])
def list_blogs(
    q: Optional[str] = Query(None, max_length=80),
    limit: int = Query(50, ge=1, le=200),
) -> list[BlogSummary]:
    orchestrator = get_orchestrator()
    query = (q or "").strip().lower()
    posts = orchestrator.get_dataset("blog_posts")

    posts = [
        post
        for post in posts
        if post.get("status") == "published" and post.get("visibility") == "public"
    ]

    if query:
        posts = [post for post in posts if _matches_query(query, post)]

    posts.sort(key=lambda item: item.get("updated_at") or item.get("created_at") or "", reverse=True)

    categories = orchestrator.get_dataset("categories")
    category_map = {category.get("id"): category.get("name") for category in categories}

    results: list[BlogSummary] = []
    for post in posts[:limit]:
        category_id = post.get("category_id")
        results.append(
            BlogSummary(
                id=post.get("id", ""),
                slug=post.get("slug", ""),
                title=post.get("title", ""),
                excerpt=post.get("excerpt"),
                cover_image_url=post.get("cover_image_url"),
                reading_time_minutes=post.get("reading_time_minutes"),
                updated_at=post.get("updated_at"),
                category_id=category_id,
                category_name=category_map.get(category_id),
            )
        )
    return results


@router.get("/blogs/{post_identifier}", response_model=BlogDetail)
def get_blog(post_identifier: str) -> BlogDetail:
    orchestrator = get_orchestrator()
    posts = orchestrator.get_dataset("blog_posts")

    post = None
    for item in posts:
        if item.get("id") == post_identifier or item.get("slug") == post_identifier:
            post = item
            break

    if not post or post.get("status") != "published" or post.get("visibility") != "public":
        raise HTTPException(status_code=404, detail="Blog post not found.")

    categories = orchestrator.get_dataset("categories")
    category_map = {category.get("id"): category.get("name") for category in categories}
    category_id = post.get("category_id")

    content_html = post.get("content_html") or post.get("content_md")

    return BlogDetail(
        id=post.get("id", ""),
        slug=post.get("slug", ""),
        title=post.get("title", ""),
        excerpt=post.get("excerpt"),
        cover_image_url=post.get("cover_image_url"),
        reading_time_minutes=post.get("reading_time_minutes"),
        updated_at=post.get("updated_at"),
        category_id=category_id,
        category_name=category_map.get(category_id),
        content_html=content_html,
        content_text=post.get("content_text"),
    )
