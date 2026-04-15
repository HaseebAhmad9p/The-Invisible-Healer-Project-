from __future__ import annotations

import os
import re
from typing import Any, Iterable

from ..core.config import get_settings


def is_admin_enabled() -> bool:
    settings = get_settings()
    env_mode = (
        settings.APP_ENV
        or os.environ.get("APP_ENV")
        or os.environ.get("ENV")
        or os.environ.get("ENVIRONMENT")
        or "dev"
    ).lower()
    is_prod = env_mode in {"prod", "production"}
    admin_flag = os.environ.get("ADMIN_ENABLED")
    if admin_flag is None and settings.ADMIN_ENABLED is not None:
        return settings.ADMIN_ENABLED

    if is_prod:
        return _is_truthy(admin_flag, default=False)
    return _is_truthy(admin_flag, default=True)


def get_allowed_admin_user_ids() -> set[str]:
    settings = get_settings()
    raw_value = (
        os.environ.get("ADMIN_ALLOWED_USER_IDS")
        or settings.ADMIN_ALLOWED_USER_IDS
        or ""
    ).strip()
    if not raw_value:
        return set()
    return {item.strip() for item in raw_value.split(",") if item.strip()}


def is_admin_user_id(user_id: str | None) -> bool:
    normalized_user_id = (user_id or "").strip()
    if not normalized_user_id:
        return False

    allowed_user_ids = get_allowed_admin_user_ids()
    if not allowed_user_ids:
        return False

    return normalized_user_id in allowed_user_ids


def generate_health_issue_id(name: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(name)
    base = f"dis_{slug}" if slug else "dis_issue"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_symptom_id(name: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(name)
    base = f"sym_{slug}" if slug else "sym_symptom"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_question_id(text: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(text)
    base = f"q_{slug}" if slug else "q_question"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_category_id(name: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(name)
    base = f"cat_{slug}" if slug else "cat_category"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_red_flag_id(name: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(name)
    base = f"rf_{slug}" if slug else "rf_flag"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_remedy_id(name: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(name)
    base = f"rem_{slug}" if slug else "rem_remedy"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_product_id(name: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(name)
    base = f"prod_{slug}" if slug else "prod_product"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_food_id(name: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(name)
    base = f"food_{slug}" if slug else "food_item"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_food_category_id(name: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(name)
    base = f"fcat_{slug}" if slug else "fcat_category"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_blog_post_id(title: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(title)
    base = f"blog_{slug}" if slug else "blog_post"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_blog_slug(title: str, existing_slugs: Iterable[str]) -> str:
    """Generate a URL-friendly slug from a title."""
    slug = _hyphen_slugify(title)
    base = slug if slug else "blog-post"
    candidate = base
    counter = 2
    existing = set(existing_slugs)
    while candidate in existing:
        candidate = f"{base}-{counter}"
        counter += 1
    return candidate


def generate_video_id(title: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(title)
    base = f"vid_{slug}" if slug else "vid_video"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_video_slug(title: str, existing_slugs: Iterable[str]) -> str:
    """Generate a URL-friendly slug from a title."""
    slug = _hyphen_slugify(title)
    base = slug if slug else "video"
    candidate = base
    counter = 2
    existing = set(existing_slugs)
    while candidate in existing:
        candidate = f"{base}-{counter}"
        counter += 1
    return candidate


def generate_doctor_id(name: str, existing_ids: Iterable[str]) -> str:
    slug = _slugify(name)
    base = f"doc_{slug}" if slug else "doc_doctor"
    candidate = base
    counter = 2
    existing = set(existing_ids)
    while candidate in existing:
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


def generate_consultation_public_id() -> str:
    """Generate a human-friendly public ID for consultation requests."""
    import random
    import string
    chars = string.ascii_uppercase.replace('I', '').replace('O', '') + string.digits.replace('0', '').replace('1', '')
    suffix = ''.join(random.choice(chars) for _ in range(6))
    return f"CONS-{suffix}"


def preserve_rich_content(payload: Any, current: Any) -> Any:
    """Preserve rich content fields when a payload omits them."""
    updates = {}
    for field in ("content_html", "content_text", "content_json"):
        incoming = getattr(payload, field, None)
        if incoming is None or incoming == "":
            updates[field] = getattr(current, field, None)
    return payload.model_copy(update=updates) if updates else payload


def _hyphen_slugify(value: str) -> str:
    """Create a URL-friendly slug with hyphens instead of underscores."""
    slug = re.sub(r"\s+", "-", value.strip().lower())
    slug = re.sub(r"[^a-z0-9-]+", "", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug


def _slugify(value: str) -> str:
    slug = re.sub(r"\s+", "_", value.strip().lower())
    slug = re.sub(r"[^a-z0-9_]+", "", slug)
    slug = re.sub(r"_+", "_", slug).strip("_")
    return slug


def _is_truthy(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "y", "on"}
