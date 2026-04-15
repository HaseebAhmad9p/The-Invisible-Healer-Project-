"""Doctors CRUD routes."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Query

from ..base import (
    build_delete_result,
    parse_entity,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_doctor_id
from ...schemas.admin.care import Doctor, DoctorPayload
from ...schemas.admin.common import DeleteResult
from ...services.storage.supabase_store import get_supabase_store

router = APIRouter(prefix="/doctors", tags=["admin-doctors"])

store = get_supabase_store()

ENTITY_TYPE = "doctors"


def _parse_doctor(raw: dict) -> Doctor:
    return parse_entity(Doctor, raw, "doctor")


@router.get("", response_model=list[Doctor])
def list_doctors(
    status: Optional[str] = Query(None, description="Filter by status (active/inactive)"),
    is_featured: Optional[bool] = Query(None, description="Filter by featured status"),
    specialty_category_id: Optional[str] = Query(None, description="Filter by specialty category"),
    q: Optional[str] = Query(None, description="Search in name"),
) -> list[Doctor]:
    """List all doctors with optional filters."""
    items = store.list_entities(ENTITY_TYPE)
    results: list[Doctor] = []

    for item in items:
        # Apply filters
        if status and item.get("status") != status:
            continue
        if is_featured is not None and item.get("is_featured") != is_featured:
            continue
        if specialty_category_id:
            specialty_ids = item.get("specialty_category_ids", []) or []
            if specialty_category_id not in specialty_ids:
                continue
        if q:
            name = item.get("full_name", "") or item.get("display_name", "")
            if q.lower() not in name.lower():
                continue

        results.append(_parse_doctor(item))

    # Sort by sort_order, then by name
    results.sort(key=lambda x: (x.sort_order, x.full_name))
    return results


@router.get("/{entity_id}", response_model=Doctor)
def get_doctor(entity_id: str) -> Doctor:
    """Get a single doctor by ID."""
    raw = store.read_entity(ENTITY_TYPE, entity_id)
    if raw is None:
        raise_not_found("Doctor")
    return _parse_doctor(raw)


@router.post("", response_model=Doctor, status_code=201)
def create_doctor(payload: DoctorPayload) -> Doctor:
    """Create a new doctor."""
    existing_ids = store.list_entity_ids(ENTITY_TYPE)
    entity_id = payload.id or generate_doctor_id(payload.full_name, existing_ids)

    if store.read_entity(ENTITY_TYPE, entity_id) is not None:
        raise_conflict("Doctor already exists", entity_id)

    now = datetime.now(timezone.utc)
    doctor = Doctor(
        id=entity_id,
        created_at=now,
        updated_at=now,
        **payload.model_dump(exclude={"id"}),
    )

    store.create_entity(ENTITY_TYPE, entity_id, doctor.model_dump(mode="json"))
    return doctor


@router.put("/{entity_id}", response_model=Doctor)
def update_doctor(entity_id: str, payload: DoctorPayload) -> Doctor:
    """Update an existing doctor."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Doctor")

    if payload.id and payload.id != entity_id:
        raise_bad_request("Doctor id cannot change")

    current = _parse_doctor(existing)
    doctor = Doctor(
        id=entity_id,
        created_at=current.created_at,
        updated_at=datetime.now(timezone.utc),
        **payload.model_dump(exclude={"id"}),
    )

    store.update_entity(ENTITY_TYPE, entity_id, doctor.model_dump(mode="json"))
    return doctor


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_doctor(entity_id: str) -> DeleteResult:
    """Delete a doctor."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Doctor")
    store.delete_entity(ENTITY_TYPE, entity_id)
    return build_delete_result("Doctor")


@router.post("/{entity_id}/activate", response_model=Doctor)
def activate_doctor(entity_id: str) -> Doctor:
    """Activate a doctor."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Doctor")

    current = _parse_doctor(existing)
    if current.status == "active":
        raise_bad_request("Doctor is already active")

    doctor = current.model_copy(update={"status": "active", "updated_at": datetime.now(timezone.utc)})
    store.update_entity(ENTITY_TYPE, entity_id, doctor.model_dump(mode="json"))
    return doctor


@router.post("/{entity_id}/deactivate", response_model=Doctor)
def deactivate_doctor(entity_id: str) -> Doctor:
    """Deactivate a doctor."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Doctor")

    current = _parse_doctor(existing)
    if current.status == "inactive":
        raise_bad_request("Doctor is already inactive")

    doctor = current.model_copy(update={"status": "inactive", "updated_at": datetime.now(timezone.utc)})
    store.update_entity(ENTITY_TYPE, entity_id, doctor.model_dump(mode="json"))
    return doctor


@router.post("/{entity_id}/toggle-featured", response_model=Doctor)
def toggle_featured_doctor(entity_id: str) -> Doctor:
    """Toggle the featured status of a doctor."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Doctor")

    current = _parse_doctor(existing)
    doctor = current.model_copy(update={
        "is_featured": not current.is_featured,
        "updated_at": datetime.now(timezone.utc)
    })
    store.update_entity(ENTITY_TYPE, entity_id, doctor.model_dump(mode="json"))
    return doctor
