from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .common import (
    BlogPostStatus,
    BlogPostVisibility,
    ID_PATTERN,
    Metadata,
    VideoSourceType,
    VideoStatus,
    validate_url,
)


class BlogSource(BaseModel):
    """Citation/source for blog or video content."""

    model_config = ConfigDict(extra="forbid")

    title: str
    publisher: str | None = None
    url: str | None = None
    date: str | None = None


class BlogPostPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    title: str
    slug: str
    excerpt: str | None = None
    content_md: str = ""
    content_html: str | None = None
    content_text: str | None = None
    content_json: dict[str, Any] | None = None
    cover_image_url: str | None = None
    status: BlogPostStatus = "draft"
    visibility: BlogPostVisibility = "public"
    category_id: str | None = None
    health_issue_ids: list[str] = Field(default_factory=list)
    symptom_ids: list[str] = Field(default_factory=list)
    food_ids: list[str] = Field(default_factory=list)
    product_ids: list[str] = Field(default_factory=list)
    remedy_ids: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    reading_time_minutes: int | None = None
    seo_title: str | None = None
    seo_description: str | None = None
    sources: list[BlogSource] = Field(default_factory=list)
    medical_disclaimer: str = Field(
        default=(
            "This content is for educational purposes only and is not a substitute for "
            "professional medical advice, diagnosis, or treatment. Always seek the advice of "
            "your physician or other qualified health provider with any questions you may have "
            "regarding a medical condition."
        )
    )
    author_user_id: str | None = None

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("blog_"):
            raise ValueError("id must start with 'blog_'")
        suffix = value.removeprefix("blog_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        if not value:
            raise ValueError("slug is required")
        if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", value):
            raise ValueError("slug must be lowercase with hyphens only (e.g., 'my-blog-post')")
        return value

    @field_validator("cover_image_url")
    @classmethod
    def validate_cover_url(cls, value: str | None) -> str | None:
        return validate_url(value, "cover_image_url")


class BlogPost(BlogPostPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    metadata: Metadata


class VideoPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    title: str
    slug: str
    description: str | None = None
    source_type: VideoSourceType
    source_url: str
    embed_url: str | None = None
    thumbnail_url: str | None = None
    duration_seconds: int | None = None
    transcript_text: str | None = None
    status: VideoStatus = "draft"
    category_id: str | None = None
    health_issue_ids: list[str] = Field(default_factory=list)
    symptom_ids: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    sources: list[BlogSource] = Field(default_factory=list)
    medical_disclaimer: str = Field(
        default=(
            "This video is for educational purposes only and is not a substitute for "
            "professional medical advice, diagnosis, or treatment. Always seek the advice of "
            "your physician or other qualified health provider with any questions you may have "
            "regarding a medical condition."
        )
    )
    created_by_user_id: str | None = None

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("vid_"):
            raise ValueError("id must start with 'vid_'")
        suffix = value.removeprefix("vid_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        if not value:
            raise ValueError("slug is required")
        if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", value):
            raise ValueError("slug must be lowercase with hyphens only (e.g., 'my-video-slug')")
        return value

    @field_validator("source_url", "embed_url", "thumbnail_url")
    @classmethod
    def validate_video_urls(cls, value: str | None) -> str | None:
        return validate_url(value, "URL")


class Video(VideoPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    metadata: Metadata


__all__ = [
    "BlogPost",
    "BlogPostPayload",
    "BlogSource",
    "Video",
    "VideoPayload",
]
