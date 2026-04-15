from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter

logger = logging.getLogger(__name__)

from ..base import (
    build_delete_result,
    parse_entity,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_red_flag_id
from ...schemas.admin.common import DeleteResult
from ...schemas.red_flag import RED_FLAG_ID_PATTERN, RedFlag, RedFlagMetadata, RedFlagPayload
from ...services.storage.supabase_store import get_supabase_store
from ...services.validators.referential import cleanup_red_flag_references

router = APIRouter(prefix="/red-flags", tags=["admin-red-flags"])

store = get_supabase_store()

ALLOWED_URGENCY = {"urgent", "emergency", "clinician_soon"}


def _parse_red_flag(raw: dict) -> RedFlag:
    # Ensure linked_symptoms exists and handle various formats
    if "linked_symptoms" not in raw:
        raw["linked_symptoms"] = []
    elif raw["linked_symptoms"] is None:
        raw["linked_symptoms"] = []
    # Handle old format where linked_symptoms might be list of strings instead of objects
    elif raw["linked_symptoms"] and isinstance(raw["linked_symptoms"][0], str):
        raw["linked_symptoms"] = [{"symptom_id": sid} for sid in raw["linked_symptoms"]]

    # Ensure triggers exists and handle various formats
    if "triggers" not in raw:
        raw["triggers"] = []
    elif raw["triggers"] is None:
        raw["triggers"] = []
    # Convert old dict triggers format to new list format
    elif isinstance(raw["triggers"], dict):
        raw["triggers"] = []

    try:
        return parse_entity(RedFlag, raw, "red flag")
    except Exception as e:
        logger.error(f"Red flag parse error - data: {raw}, error: {e}")
        raise


def _validate_payload(payload: RedFlagPayload) -> None:
    if payload.id and not RED_FLAG_ID_PATTERN.match(payload.id):
        raise_bad_request("Red flag id must match ^rf_[a-z0-9_]+$")
    if not payload.name.strip():
        raise_bad_request("Red flag name is required")
    if not payload.category_id.strip():
        raise_bad_request("category_id is required")
    if not payload.urgency.strip():
        raise_bad_request("urgency is required")
    if payload.urgency not in ALLOWED_URGENCY:
        raise_bad_request("urgency must be clinician_soon, urgent, or emergency")
    if not payload.message.strip():
        raise_bad_request("message is required")

    category_ids = store.list_entity_ids("categories")
    if payload.category_id not in category_ids:
        raise_bad_request(f"category_id does not exist: {payload.category_id}")


def _validate_linked_symptoms(payload: RedFlagPayload) -> None:
    """Validate that all linked symptom IDs exist"""
    symptom_ids = set(store.list_entity_ids("symptoms"))
    for link in payload.linked_symptoms:
        if link.symptom_id not in symptom_ids:
            raise_bad_request(f"Symptom does not exist: {link.symptom_id}")


@router.get("", response_model=list[RedFlag])
def list_red_flags(category_id: Optional[str] = None, symptom_id: Optional[str] = None) -> list[RedFlag]:
    items = store.list_entities("red_flags")
    red_flags = [_parse_red_flag(item) for item in items]

    if category_id:
        red_flags = [rf for rf in red_flags if rf.category_id == category_id]

    if symptom_id:
        red_flags = [
            rf for rf in red_flags
            if any(link.symptom_id == symptom_id for link in rf.linked_symptoms)
        ]

    return red_flags


@router.get("/{entity_id}", response_model=RedFlag)
def get_red_flag(entity_id: str) -> RedFlag:
    raw = store.read_entity("red_flags", entity_id)
    if raw is None:
        raise_not_found("Red flag")
    return _parse_red_flag(raw)


@router.post("", response_model=RedFlag, status_code=201)
def create_red_flag(payload: RedFlagPayload) -> RedFlag:
    _validate_payload(payload)
    _validate_linked_symptoms(payload)

    entity_id = payload.id or generate_red_flag_id(payload.name, store.list_entity_ids("red_flags"))
    if store.read_entity("red_flags", entity_id) is not None:
        raise_conflict("Red flag already exists", entity_id)

    metadata = RedFlagMetadata(version=1, last_updated=datetime.now(timezone.utc))
    red_flag = RedFlag(
        id=entity_id,
        name=payload.name.strip(),
        category_id=payload.category_id.strip(),
        urgency=payload.urgency.strip(),
        message=payload.message.strip(),
        triggers=payload.triggers,
        linked_symptoms=payload.linked_symptoms,
        metadata=metadata,
    )
    store.create_entity("red_flags", entity_id, red_flag.model_dump(mode="json"))
    return red_flag


@router.put("/{entity_id}", response_model=RedFlag)
def update_red_flag(entity_id: str, payload: RedFlagPayload) -> RedFlag:
    existing = store.read_entity("red_flags", entity_id)
    if existing is None:
        raise_not_found("Red flag")
    if payload.id and payload.id != entity_id:
        raise_bad_request("Red flag id cannot change")

    _validate_payload(payload)
    _validate_linked_symptoms(payload)

    current = _parse_red_flag(existing)
    metadata = RedFlagMetadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    red_flag = RedFlag(
        id=entity_id,
        name=payload.name.strip(),
        category_id=payload.category_id.strip(),
        urgency=payload.urgency.strip(),
        message=payload.message.strip(),
        triggers=payload.triggers if payload.triggers else current.triggers,
        linked_symptoms=payload.linked_symptoms,
        metadata=metadata,
    )
    store.update_entity("red_flags", entity_id, red_flag.model_dump(mode="json"))
    return red_flag


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_red_flag(entity_id: str) -> DeleteResult:
    existing = store.read_entity("red_flags", entity_id)
    if existing is None:
        raise_not_found("Red flag")
    references = cleanup_red_flag_references(entity_id, store)
    store.delete_entity("red_flags", entity_id)
    return build_delete_result("Red flag", references)
