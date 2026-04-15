from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from ..base import (
    build_delete_result,
    parse_entity,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_food_category_id
from ...schemas.admin.common import DeleteResult, Metadata
from ...schemas.admin.foods import FoodCategory, FoodCategoryPayload
from ...services.storage.supabase_store import get_supabase_store
from ...services.validators.referential import cleanup_food_category_references

router = APIRouter(prefix="/food-categories", tags=["admin-food-categories"])

store = get_supabase_store()


def _parse_food_category(raw: dict) -> FoodCategory:
    return parse_entity(FoodCategory, raw, "food category")


@router.get("", response_model=list[FoodCategory])
def list_food_categories() -> list[FoodCategory]:
    """List all food categories."""
    items = store.list_entities("food_categories")
    return [_parse_food_category(item) for item in items]


@router.get("/{entity_id}", response_model=FoodCategory)
def get_food_category(entity_id: str) -> FoodCategory:
    """Get a single food category by ID."""
    raw = store.read_entity("food_categories", entity_id)
    if raw is None:
        raise_not_found("Food category")
    return _parse_food_category(raw)


@router.post("", response_model=FoodCategory, status_code=201)
def create_food_category(payload: FoodCategoryPayload) -> FoodCategory:
    """Create a new food category."""
    entity_id = payload.id or generate_food_category_id(
        payload.name,
        store.list_entity_ids("food_categories"),
    )
    if store.read_entity("food_categories", entity_id) is not None:
        raise_conflict("Food category already exists", entity_id)

    metadata = Metadata(version=1, last_updated=datetime.now(timezone.utc))
    category = FoodCategory(
        id=entity_id,
        metadata=metadata,
        **payload.model_dump(exclude={"id"}),
    )
    store.create_entity(
        "food_categories",
        entity_id,
        category.model_dump(mode="json"),
    )
    return category


@router.put("/{entity_id}", response_model=FoodCategory)
def update_food_category(entity_id: str, payload: FoodCategoryPayload) -> FoodCategory:
    """Update an existing food category."""
    existing = store.read_entity("food_categories", entity_id)
    if existing is None:
        raise_not_found("Food category")
    if payload.id and payload.id != entity_id:
        raise_bad_request("Food category id cannot change")

    current = _parse_food_category(existing)
    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    category = FoodCategory(
        id=entity_id,
        metadata=metadata,
        **payload.model_dump(exclude={"id"}),
    )
    store.update_entity(
        "food_categories",
        entity_id,
        category.model_dump(mode="json"),
    )
    return category


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_food_category(entity_id: str) -> DeleteResult:
    """Delete a food category.

    Note: Any foods referencing this category will be reassigned to null.
    """
    existing = store.read_entity("food_categories", entity_id)
    if existing is None:
        raise_not_found("Food category")

    references = cleanup_food_category_references(entity_id, store)

    store.delete_entity("food_categories", entity_id)
    return build_delete_result("Food category", references)
