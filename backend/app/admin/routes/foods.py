from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from ..base import (
    build_delete_result,
    parse_entity,
    parse_entity_list,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_food_id, preserve_rich_content
from ...schemas.admin.common import DeleteResult, Metadata
from ...schemas.admin.foods import Food, FoodPayload, FoodSymptomLink, FoodSymptomLinkInput
from ...services.storage.supabase_store import get_supabase_store
from ...services.validators.referential import cleanup_food_references

router = APIRouter(prefix="/foods", tags=["admin-foods"])

store = get_supabase_store()


def _parse_food(raw: dict) -> Food:
    # Normalize flexible fields for backward compatibility
    if not isinstance(raw.get("benefits"), list):
        raw["benefits"] = []
    if not isinstance(raw.get("risks"), list):
        raw["risks"] = []
    if not isinstance(raw.get("tags"), list):
        raw["tags"] = []
    if not isinstance(raw.get("aliases"), list):
        raw["aliases"] = []
    if raw.get("nutritional_context") is None or not isinstance(raw.get("nutritional_context"), dict):
        raw["nutritional_context"] = {}
    return parse_entity(Food, raw, "food")


def _parse_food_symptom_links(raw: list[dict]) -> list[FoodSymptomLink]:
    return parse_entity_list(FoodSymptomLink, raw, "food symptom link")


def _links_for_food(food_id: str) -> list[FoodSymptomLink]:
    """Get all symptom links for a specific food."""
    raw_links = store.read_links("food_symptoms.json")
    links = _parse_food_symptom_links(raw_links)
    return [link for link in links if link.food_id == food_id]


def _replace_food_symptom_links(food_id: str, linked_symptoms: list[FoodSymptomLinkInput]) -> list[FoodSymptomLink]:
    """Replace all symptom links for a food with new ones."""
    raw_links = store.read_links("food_symptoms.json")
    remaining = [link for link in raw_links if link.get("food_id") != food_id]
    next_links = [
        FoodSymptomLink(food_id=food_id, **link.model_dump()).model_dump(mode="json")
        for link in linked_symptoms
    ]
    store.write_links("food_symptoms.json", remaining + next_links)
    return [FoodSymptomLink.model_validate(item) for item in next_links]


@router.get("", response_model=list[Food])
def list_foods() -> list[Food]:
    """List all foods with their symptom links."""
    items = store.list_entities("foods")
    results: list[Food] = []
    for item in items:
        food = _parse_food(item)
        linked = _links_for_food(food.id)
        results.append(food.model_copy(update={"linked_symptoms": linked}))
    return results


@router.get("/{entity_id}", response_model=Food)
def get_food(entity_id: str) -> Food:
    """Get a single food by ID."""
    raw = store.read_entity("foods", entity_id)
    if raw is None:
        raise_not_found("Food")
    food = _parse_food(raw)
    linked = _links_for_food(food.id)
    return food.model_copy(update={"linked_symptoms": linked})


@router.post("", response_model=Food, status_code=201)
def create_food(payload: FoodPayload) -> Food:
    """Create a new food entry."""
    entity_id = payload.id or generate_food_id(
        payload.name,
        store.list_entity_ids("foods"),
    )
    if store.read_entity("foods", entity_id) is not None:
        raise_conflict("Food already exists", entity_id)

    # Validate category if provided
    if payload.category_id:
        if store.read_entity("food_categories", payload.category_id) is None:
            raise_bad_request(f"Food category '{payload.category_id}' not found")

    # Validate symptom references
    for link in payload.linked_symptoms:
        if store.read_entity("symptoms", link.symptom_id) is None:
            raise_bad_request(f"Symptom '{link.symptom_id}' not found")

    metadata = Metadata(version=1, last_updated=datetime.now(timezone.utc))

    # Convert nutritional_context to dict for storage
    food_data = payload.model_dump(exclude={"id", "linked_symptoms"})
    food_data["nutritional_context"] = payload.nutritional_context.model_dump(exclude_none=True)

    food = Food(
        id=entity_id,
        metadata=metadata,
        **food_data,
        linked_symptoms=[],
    )
    store.create_entity(
        "foods",
        entity_id,
        food.model_dump(mode="json", exclude={"linked_symptoms"}),
    )
    linked = _replace_food_symptom_links(entity_id, payload.linked_symptoms)
    return food.model_copy(update={"linked_symptoms": linked})


@router.put("/{entity_id}", response_model=Food)
def update_food(entity_id: str, payload: FoodPayload) -> Food:
    """Update an existing food."""
    existing = store.read_entity("foods", entity_id)
    if existing is None:
        raise_not_found("Food")
    if payload.id and payload.id != entity_id:
        raise_bad_request("Food id cannot change")

    # Validate category if provided
    if payload.category_id:
        if store.read_entity("food_categories", payload.category_id) is None:
            raise_bad_request(f"Food category '{payload.category_id}' not found")

    # Validate symptom references
    for link in payload.linked_symptoms:
        if store.read_entity("symptoms", link.symptom_id) is None:
            raise_bad_request(f"Symptom '{link.symptom_id}' not found")

    current = _parse_food(existing)
    payload = preserve_rich_content(payload, current)
    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))

    # Convert nutritional_context to dict for storage
    food_data = payload.model_dump(exclude={"id", "linked_symptoms"})
    food_data["nutritional_context"] = payload.nutritional_context.model_dump(exclude_none=True)

    food = Food(
        id=entity_id,
        metadata=metadata,
        **food_data,
        linked_symptoms=[],
    )
    store.update_entity(
        "foods",
        entity_id,
        food.model_dump(mode="json", exclude={"linked_symptoms"}),
    )
    linked = _replace_food_symptom_links(entity_id, payload.linked_symptoms)
    return food.model_copy(update={"linked_symptoms": linked})


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_food(entity_id: str) -> DeleteResult:
    """Delete a food entry."""
    existing = store.read_entity("foods", entity_id)
    if existing is None:
        raise_not_found("Food")
    references = cleanup_food_references(entity_id, store)
    store.delete_entity("foods", entity_id)
    return build_delete_result("Food", references)
