from __future__ import annotations

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter

from ..base import (
    build_delete_result,
    parse_entity,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_symptom_id, preserve_rich_content
from ...schemas.admin.common import DeleteResult, FoodRelationshipType, Metadata
from ...schemas.admin.products import Product
from ...schemas.admin.remedies import Remedy
from ...schemas.admin.symptoms import Symptom, SymptomFoodLink, SymptomFoodLinkInput, SymptomPayload, SymptomSummary
from ...schemas.red_flag import RedFlag
from ...services.storage.supabase_store import get_supabase_store
from ...services.validators.referential import (
    cleanup_symptom_references,
    validate_symptom_references,
)

router = APIRouter(prefix="/symptoms", tags=["admin-symptoms"])

store = get_supabase_store()


def _parse_product(raw: dict) -> Product:
    raw.pop("linked_symptoms", None)
    return parse_entity(Product, raw, "product")


def _parse_remedy(raw: dict) -> Remedy:
    raw.pop("linked_symptoms", None)
    return parse_entity(Remedy, raw, "remedy")


def _parse_red_flag(raw: dict) -> RedFlag:
    if not isinstance(raw.get("linked_symptoms"), list):
        raw["linked_symptoms"] = []
    if not isinstance(raw.get("triggers"), list):
        raw["triggers"] = []
    return parse_entity(RedFlag, raw, "red_flag")


def _map_relationship_to_db(rel: FoodRelationshipType) -> str:
    """Map 'include'/'avoid' to 'helps'/'worsens' for the junction table."""
    return "helps" if rel == "include" else "worsens"


def _map_relationship_from_db(db_rel: str) -> FoodRelationshipType:
    """Map 'helps'/'worsens' back to 'include'/'avoid'."""
    return "include" if db_rel in {"helps", "include"} else "avoid"


def _group_food_links_by_symptom(rows: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        symptom_id = row.get("symptom_id")
        if symptom_id:
            grouped.setdefault(str(symptom_id), []).append(row)
    return grouped


def _split_food_links(rows: list[dict]) -> tuple[List[SymptomFoodLink], List[SymptomFoodLink]]:
    # Get the set of valid field names for SymptomFoodLink
    valid_fields = set(SymptomFoodLink.model_fields.keys())

    include = []
    avoid = []
    for row in rows:
        row_data = dict(row)
        # Convert DB relationship back to model type
        row_data["relationship_type"] = _map_relationship_from_db(
            str(row_data.get("relationship_type") or "")
        )
        # Keep only valid fields to avoid Pydantic validation errors
        filtered_row = {k: v for k, v in row_data.items() if k in valid_fields}
        link = SymptomFoodLink(**filtered_row)
        if link.relationship_type == "include":
            include.append(link)
        else:
            avoid.append(link)
    return include, avoid


def _fetch_food_links(symptom_id: str) -> tuple[List[SymptomFoodLink], List[SymptomFoodLink]]:
    """Retrieve food links from symptom_foods and split into include/avoid."""
    return _split_food_links(store.get_foods_for_symptom(symptom_id))


def _parse_symptom(raw: dict) -> Symptom:
    # Ensure list fields exist for backward compatibility
    if not isinstance(raw.get("patient_phrases"), list):
        raw["patient_phrases"] = []
    if not isinstance(raw.get("synonyms"), list):
        raw["synonyms"] = []
    if not isinstance(raw.get("linked_products"), list):
        raw["linked_products"] = []
    if not isinstance(raw.get("linked_remedies"), list):
        raw["linked_remedies"] = []

    # Parse core symptom (foods will be added separately)
    symptom = parse_entity(Symptom, raw, "symptom")

    # Fetch food links from junction table
    symptom.foods_to_include, symptom.foods_to_avoid = _fetch_food_links(symptom.id)
    return symptom


def _parse_symptom_summary(raw: dict) -> SymptomSummary:
    item = dict(raw)
    item["linked_product_ids"] = [
        str(link.get("product_id"))
        for link in (item.get("linked_products") or [])
        if isinstance(link, dict) and link.get("product_id")
    ]
    item["linked_remedy_ids"] = [
        str(link.get("remedy_id"))
        for link in (item.get("linked_remedies") or [])
        if isinstance(link, dict) and link.get("remedy_id")
    ]
    return parse_entity(SymptomSummary, item, "symptom summary")


def _save_food_links(
    symptom_id: str,
    include: List[SymptomFoodLinkInput],
    avoid: List[SymptomFoodLinkInput],
) -> None:
    """Insert or replace food links for a symptom."""
    rows: list[dict] = []

    for link in include + avoid:
        link_data = link.model_dump(exclude={"id"})
        link_data["relationship_type"] = _map_relationship_to_db(link.relationship_type)
        rows.append(link_data)
    store.replace_symptom_food_links(symptom_id, rows)


@router.get("", response_model=list[Symptom])
def list_symptoms() -> list[Symptom]:
    items = store.list_entities("symptoms")
    food_links_by_symptom = _group_food_links_by_symptom(store.list_entities("symptom_foods"))
    symptoms = []
    for raw in items:
        symptom = parse_entity(Symptom, raw, "symptom")
        symptom.foods_to_include, symptom.foods_to_avoid = _split_food_links(
            food_links_by_symptom.get(symptom.id, [])
        )
        symptoms.append(symptom)
    return symptoms


@router.get("/summary", response_model=list[SymptomSummary])
def list_symptom_summaries() -> list[SymptomSummary]:
    return [_parse_symptom_summary(item) for item in store.list_entities("symptoms")]


@router.get("/{entity_id}", response_model=Symptom)
def get_symptom(entity_id: str) -> Symptom:
    raw = store.read_entity("symptoms", entity_id)
    if raw is None:
        raise_not_found("Symptom")
    return _parse_symptom(raw)


@router.post("", response_model=Symptom, status_code=201)
def create_symptom(payload: SymptomPayload) -> Symptom:
    entity_id = payload.id or generate_symptom_id(payload.name, store.list_entity_ids("symptoms"))
    if store.read_entity("symptoms", entity_id) is not None:
        raise_conflict("Symptom already exists", entity_id)

    validate_symptom_references(payload, store)

    # Prepare core symptom data (exclude food lists – they will be stored separately)
    core_data = payload.model_dump(exclude={"id", "foods_to_include", "foods_to_avoid"})
    metadata = Metadata(version=1, last_updated=datetime.now(timezone.utc))
    symptom = Symptom(
        id=entity_id,
        metadata=metadata,
        **core_data,
        # Foods will be loaded later, so set empty for now
        foods_to_include=[],
        foods_to_avoid=[],
    )

    # Store core symptom – EXCLUDE the food fields
    store.create_entity(
        "symptoms",
        entity_id,
        symptom.model_dump(mode="json", exclude={"foods_to_include", "foods_to_avoid"})
    )

    # Store food links in junction table
    _save_food_links(entity_id, payload.foods_to_include, payload.foods_to_avoid)

    # Return full symptom with foods loaded
    symptom.foods_to_include, symptom.foods_to_avoid = _fetch_food_links(entity_id)
    return symptom


@router.put("/{entity_id}", response_model=Symptom)
def update_symptom(entity_id: str, payload: SymptomPayload) -> Symptom:
    existing = store.read_entity("symptoms", entity_id)
    if existing is None:
        raise_not_found("Symptom")
    if payload.id and payload.id != entity_id:
        raise_bad_request("Symptom id cannot change")

    validate_symptom_references(payload, store)

    current = _parse_symptom(existing)
    payload = preserve_rich_content(payload, current)

    # Update core data
    core_data = payload.model_dump(exclude={"id", "foods_to_include", "foods_to_avoid"})
    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    symptom = Symptom(
        id=entity_id,
        metadata=metadata,
        **core_data,
        foods_to_include=[],
        foods_to_avoid=[],
    )

    # Update core symptom – EXCLUDE the food fields
    store.update_entity(
        "symptoms",
        entity_id,
        symptom.model_dump(mode="json", exclude={"foods_to_include", "foods_to_avoid"})
    )

    # Replace food links in the junction table
    _save_food_links(entity_id, payload.foods_to_include, payload.foods_to_avoid)

    # Return full symptom with foods loaded
    symptom.foods_to_include, symptom.foods_to_avoid = _fetch_food_links(entity_id)
    return symptom


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_symptom(entity_id: str) -> DeleteResult:
    existing = store.read_entity("symptoms", entity_id)
    if existing is None:
        raise_not_found("Symptom")

    # Remove all food links first
    store.replace_symptom_food_links(entity_id, [])

    references = cleanup_symptom_references(entity_id, store)
    store.delete_entity("symptoms", entity_id)
    return build_delete_result("Symptom", references)


# ============================================
# Reverse lookup endpoints
# ============================================

@router.get("/{entity_id}/linked-products", response_model=List[Product])
def get_linked_products(entity_id: str) -> List[Product]:
    existing = store.read_entity("symptoms", entity_id)
    if existing is None:
        raise_not_found("Symptom")

    symptom = _parse_symptom(existing)
    linked_ids = [link.product_id for link in symptom.linked_products]
    if not linked_ids:
        return []

    product_map = {item.get("id"): _parse_product(item) for item in store.list_entities("products")}
    return [product_map[pid] for pid in linked_ids if pid in product_map]


@router.get("/{entity_id}/linked-remedies", response_model=List[Remedy])
def get_linked_remedies(entity_id: str) -> List[Remedy]:
    existing = store.read_entity("symptoms", entity_id)
    if existing is None:
        raise_not_found("Symptom")

    symptom = _parse_symptom(existing)
    linked_ids = [link.remedy_id for link in symptom.linked_remedies]
    if not linked_ids:
        return []

    remedy_map = {item.get("id"): _parse_remedy(item) for item in store.list_entities("remedies")}
    return [remedy_map[rid] for rid in linked_ids if rid in remedy_map]


@router.get("/{entity_id}/linked-red-flags", response_model=List[RedFlag])
def get_linked_red_flags(entity_id: str) -> List[RedFlag]:
    existing = store.read_entity("symptoms", entity_id)
    if existing is None:
        raise_not_found("Symptom")

    red_flags = []
    for item in store.list_entities("red_flags"):
        red_flag = _parse_red_flag(item)
        for link in red_flag.linked_symptoms:
            if link.symptom_id == entity_id:
                red_flags.append(red_flag)
                break
    return red_flags
