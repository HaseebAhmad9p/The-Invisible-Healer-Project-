from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from ..base import (
    clean_optional_text,
    build_delete_result,
    parse_entity,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_category_id, preserve_rich_content
from ...schemas.category import (
    CATEGORY_ID_PATTERN,
    Category,
    CategoryMetadata,
    CategoryPayload,
)
from ...schemas.admin.common import DeleteResult
from ...services.storage.supabase_store import get_supabase_store
from ...services.validators.referential import cleanup_category_references

router = APIRouter(prefix="/categories", tags=["admin-categories"])

store = get_supabase_store()

ALLOWED_STATUSES = {"active", "deprecated"}


def _parse_category(raw: dict) -> Category:
    return parse_entity(Category, raw, "category")


def _validate_payload(payload: CategoryPayload) -> None:
    if not payload.name.strip():
        raise_bad_request("Category name is required")
    if payload.id and not CATEGORY_ID_PATTERN.match(payload.id):
        raise_bad_request("Category id must match ^cat_[a-z0-9_]+$")
    if payload.status is not None and payload.status not in ALLOWED_STATUSES:
        raise_bad_request("Status must be active or deprecated")


def _validate_parent_category(parent_category_id: str | None, entity_id: str | None = None) -> None:
    if parent_category_id is None:
        return
    if entity_id and parent_category_id == entity_id:
        raise_bad_request("parent_category_id cannot reference itself")
    category_ids = store.list_entity_ids("categories")
    if parent_category_id not in category_ids:
        raise_bad_request("Unknown parent_category_id", [parent_category_id])


@router.get("", response_model=list[Category])
def list_categories() -> list[Category]:
    items = store.list_entities("categories")
    return [_parse_category(item) for item in items]


@router.get("/{entity_id}", response_model=Category)
def get_category(entity_id: str) -> Category:
    raw = store.read_entity("categories", entity_id)
    if raw is None:
        raise_not_found("Category")
    return _parse_category(raw)


@router.post("", response_model=Category, status_code=201)
def create_category(payload: CategoryPayload) -> Category:
    _validate_payload(payload)

    entity_id = payload.id or generate_category_id(payload.name, store.list_entity_ids("categories"))
    if store.read_entity("categories", entity_id) is not None:
        raise_conflict("Category already exists", entity_id)

    parent_category_id = clean_optional_text(payload.parent_category_id)
    _validate_parent_category(parent_category_id, entity_id)
    metadata = CategoryMetadata(version=1, last_updated=datetime.now(timezone.utc))
    category = Category(
        id=entity_id,
        name=payload.name.strip(),
        description=clean_optional_text(payload.description),
        parent_category_id=parent_category_id,
        content_html=clean_optional_text(payload.content_html),
        content_text=clean_optional_text(payload.content_text),
        content_json=payload.content_json,
        status=payload.status or "active",
        metadata=metadata,
    )
    store.create_entity("categories", entity_id, category.model_dump(mode="json"))
    return category


@router.put("/{entity_id}", response_model=Category)
def update_category(entity_id: str, payload: CategoryPayload) -> Category:
    existing = store.read_entity("categories", entity_id)
    if existing is None:
        raise_not_found("Category")
    if payload.id and payload.id != entity_id:
        raise_bad_request("Category id cannot change")

    _validate_payload(payload)

    current = _parse_category(existing)
    payload = preserve_rich_content(payload, current)
    if "parent_category_id" in payload.model_fields_set:
        parent_category_id = clean_optional_text(payload.parent_category_id)
    else:
        parent_category_id = current.parent_category_id
    _validate_parent_category(parent_category_id, entity_id)
    metadata = CategoryMetadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    category = Category(
        id=entity_id,
        name=payload.name.strip(),
        description=clean_optional_text(payload.description),
        parent_category_id=parent_category_id,
        content_html=clean_optional_text(payload.content_html),
        content_text=clean_optional_text(payload.content_text),
        content_json=payload.content_json,
        status=payload.status if payload.status is not None else current.status,
        metadata=metadata,
    )
    store.update_entity("categories", entity_id, category.model_dump(mode="json"))
    return category


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_category(entity_id: str) -> DeleteResult:
    existing = store.read_entity("categories", entity_id)
    if existing is None:
        raise_not_found("Category")
    references, notes = cleanup_category_references(entity_id, store)
    store.delete_entity("categories", entity_id)
    return build_delete_result("Category", references, notes)
