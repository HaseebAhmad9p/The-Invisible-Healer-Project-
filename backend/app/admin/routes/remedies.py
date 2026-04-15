from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter

from ..base import (
    clean_optional_text,
    clean_text_list,
    build_delete_result,
    parse_entity,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_remedy_id, preserve_rich_content
from ...schemas.admin.common import DeleteResult, Metadata
from ...schemas.admin.remedies import Remedy, RemedyPayload
from ...services.storage.supabase_store import get_supabase_store
from ...services.validators.referential import cleanup_remedy_references, validate_remedy_references

router = APIRouter(prefix="/remedies", tags=["admin-remedies"])

store = get_supabase_store()


def _parse_remedy(raw: dict) -> Remedy:
    # Ensure list fields exist for backward compatibility
    raw.pop("linked_symptoms", None)
    if not isinstance(raw.get("warnings"), list):
        raw["warnings"] = []
    return parse_entity(Remedy, raw, "remedy")


@router.get("", response_model=list[Remedy])
def list_remedies(category_id: Optional[str] = None, symptom_id: Optional[str] = None) -> list[Remedy]:
    items = store.list_entities("remedies")
    remedies = [_parse_remedy(item) for item in items]

    if category_id:
        remedies = [remedy for remedy in remedies if remedy.category_id == category_id]

    if symptom_id:
        symptom_raw = store.read_entity("symptoms", symptom_id)
        if symptom_raw is None:
            raise_not_found("Symptom")
        linked = symptom_raw.get("linked_remedies") or []
        linked_ids = {link.get("remedy_id") for link in linked if link.get("remedy_id")}
        remedies = [remedy for remedy in remedies if remedy.id in linked_ids]

    return remedies


@router.get("/{entity_id}", response_model=Remedy)
def get_remedy(entity_id: str) -> Remedy:
    raw = store.read_entity("remedies", entity_id)
    if raw is None:
        raise_not_found("Remedy")
    return _parse_remedy(raw)


@router.post("", response_model=Remedy, status_code=201)
def create_remedy(payload: RemedyPayload) -> Remedy:
    entity_id = payload.id or generate_remedy_id(payload.name, store.list_entity_ids("remedies"))
    if store.read_entity("remedies", entity_id) is not None:
        raise_conflict("Remedy already exists", entity_id)

    validate_remedy_references(payload, store)
    metadata = Metadata(version=1, last_updated=datetime.now(timezone.utc))
    remedy = Remedy(
        id=entity_id,
        name=payload.name.strip(),
        category_id=payload.category_id.strip(),
        action_type=payload.action_type,
        instructions=payload.instructions.strip(),
        content_html=clean_optional_text(payload.content_html),
        content_text=clean_optional_text(payload.content_text),
        content_json=payload.content_json,
        dosage_amount=clean_optional_text(payload.dosage_amount),
        duration=clean_optional_text(payload.duration),
        warnings=clean_text_list(payload.warnings),
        metadata=metadata,
    )
    store.create_entity("remedies", entity_id, remedy.model_dump(mode="json"))
    return remedy


@router.put("/{entity_id}", response_model=Remedy)
def update_remedy(entity_id: str, payload: RemedyPayload) -> Remedy:
    existing = store.read_entity("remedies", entity_id)
    if existing is None:
        raise_not_found("Remedy")
    if payload.id and payload.id != entity_id:
        raise_bad_request("Remedy id cannot change")

    validate_remedy_references(payload, store)
    current = _parse_remedy(existing)
    payload = preserve_rich_content(payload, current)
    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    remedy = Remedy(
        id=entity_id,
        name=payload.name.strip(),
        category_id=payload.category_id.strip(),
        action_type=payload.action_type,
        instructions=payload.instructions.strip(),
        content_html=clean_optional_text(payload.content_html),
        content_text=clean_optional_text(payload.content_text),
        content_json=payload.content_json,
        dosage_amount=clean_optional_text(payload.dosage_amount),
        duration=clean_optional_text(payload.duration),
        warnings=clean_text_list(payload.warnings),
        metadata=metadata,
    )
    store.update_entity("remedies", entity_id, remedy.model_dump(mode="json"))
    return remedy


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_remedy(entity_id: str) -> DeleteResult:
    existing = store.read_entity("remedies", entity_id)
    if existing is None:
        raise_not_found("Remedy")
    references = cleanup_remedy_references(entity_id, store)
    store.delete_entity("remedies", entity_id)
    return build_delete_result("Remedy", references)
