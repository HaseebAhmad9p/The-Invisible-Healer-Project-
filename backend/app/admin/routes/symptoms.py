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
from ...schemas.admin import (
    DeleteResult,
    Metadata,
    Symptom,
    SymptomPayload,
    Product,
    Remedy,
    RedFlag,
    FoodSymptomLink,      # <-- added import
)
from ...services.storage.supabase_store import get_supabase_store
from ...services.validators.referential import (
    cleanup_symptom_references,
    validate_symptom_references,
)

router = APIRouter(prefix="/symptoms", tags=["admin-symptoms"])

store = get_supabase_store()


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
    if not isinstance(raw.get("foods_to_include"), list):
        raw["foods_to_include"] = []
    if not isinstance(raw.get("foods_to_avoid"), list):
        raw["foods_to_avoid"] = []

    return parse_entity(Symptom, raw, "symptom")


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


def _enrich_food_links(links: List[dict], symptom_id: str) -> List[FoodSymptomLink]:
    """Convert FoodSymptomLinkInput dicts to FoodSymptomLink objects by adding symptom_id."""
    return [FoodSymptomLink(symptom_id=symptom_id, **link) for link in links]


@router.get("", response_model=list[Symptom])
def list_symptoms() -> list[Symptom]:
    items = store.list_entities("symptoms")
    return [_parse_symptom(item) for item in items]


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

    # Convert food links to include symptom_id
    data = payload.model_dump(exclude={"id"})
    data["foods_to_include"] = _enrich_food_links(data.get("foods_to_include", []), entity_id)
    data["foods_to_avoid"] = _enrich_food_links(data.get("foods_to_avoid", []), entity_id)

    metadata = Metadata(version=1, last_updated=datetime.now(timezone.utc))
    symptom = Symptom(
        id=entity_id,
        metadata=metadata,
        **data,
    )
    store.create_entity("symptoms", entity_id, symptom.model_dump(mode="json"))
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

    # Convert food links to include symptom_id
    data = payload.model_dump(exclude={"id"})
    data["foods_to_include"] = _enrich_food_links(data.get("foods_to_include", []), entity_id)
    data["foods_to_avoid"] = _enrich_food_links(data.get("foods_to_avoid", []), entity_id)

    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    symptom = Symptom(
        id=entity_id,
        metadata=metadata,
        **data,
    )
    store.update_entity("symptoms", entity_id, symptom.model_dump(mode="json"))
    return symptom


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_symptom(entity_id: str) -> DeleteResult:
    existing = store.read_entity("symptoms", entity_id)
    if existing is None:
        raise_not_found("Symptom")
    references = cleanup_symptom_references(entity_id, store)
    store.delete_entity("symptoms", entity_id)
    return build_delete_result("Symptom", references)


# (cleanup handled in referential.cleanup_symptom_references)


# ============================================
# Reverse lookup endpoints
# ============================================

@router.get("/{entity_id}/linked-products", response_model=List[Product])
def get_linked_products(entity_id: str) -> List[Product]:
    """Get all products linked to this symptom"""
    existing = store.read_entity("symptoms", entity_id)
    if existing is None:
        raise_not_found("Symptom")

    symptom = _parse_symptom(existing)
    linked_ids = [link.product_id for link in symptom.linked_products]
    if not linked_ids:
        return []

    product_map = {item.get("id"): _parse_product(item) for item in store.list_entities("products")}
    return [product_map[product_id] for product_id in linked_ids if product_id in product_map]


@router.get("/{entity_id}/linked-remedies", response_model=List[Remedy])
def get_linked_remedies(entity_id: str) -> List[Remedy]:
    """Get all remedies linked to this symptom"""
    existing = store.read_entity("symptoms", entity_id)
    if existing is None:
        raise_not_found("Symptom")

    symptom = _parse_symptom(existing)
    linked_ids = [link.remedy_id for link in symptom.linked_remedies]
    if not linked_ids:
        return []

    remedy_map = {item.get("id"): _parse_remedy(item) for item in store.list_entities("remedies")}
    return [remedy_map[remedy_id] for remedy_id in linked_ids if remedy_id in remedy_map]


@router.get("/{entity_id}/linked-red-flags", response_model=List[RedFlag])
def get_linked_red_flags(entity_id: str) -> List[RedFlag]:
    """Get all red flags linked to this symptom"""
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