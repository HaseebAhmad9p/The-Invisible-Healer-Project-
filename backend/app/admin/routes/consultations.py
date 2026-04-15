"""Consultation Requests CRUD routes."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Body, Query

from ..base import (
    build_delete_result,
    parse_entity,
    raise_bad_request,
    raise_not_found,
)
from ..utils import generate_consultation_public_id
from ...schemas.admin.care import ConsultationRequest, ConsultationRequestPayload
from ...schemas.admin.common import ConsultationStatus, DeleteResult
from ...services.storage.supabase_store import get_supabase_store

router = APIRouter(prefix="/consultations", tags=["admin-consultations"])

store = get_supabase_store()

ENTITY_TYPE = "consultation_requests"


def _parse_consultation(raw: dict) -> ConsultationRequest:
    return parse_entity(ConsultationRequest, raw, "consultation request")


def _get_existing_public_ids() -> set[str]:
    """Get all existing public request IDs."""
    items = store.list_entities(ENTITY_TYPE)
    return {item.get("public_request_id") for item in items if item.get("public_request_id")}


def _mask_email(email: str | None) -> str | None:
    """Mask email for privacy in list views."""
    if not email or "@" not in email:
        return email
    parts = email.split("@")
    if len(parts[0]) <= 2:
        masked_local = parts[0][0] + "***"
    else:
        masked_local = parts[0][:2] + "***"
    return f"{masked_local}@{parts[1]}"


def _mask_phone(phone: str | None) -> str | None:
    """Mask phone number for privacy in list views."""
    if not phone or len(phone) < 4:
        return phone
    return phone[:3] + "*" * (len(phone) - 6) + phone[-3:]


@router.get("", response_model=list[ConsultationRequest])
def list_consultations(
    status: Optional[str] = Query(None, description="Filter by status"),
    doctor_id: Optional[str] = Query(None, description="Filter by doctor"),
    category_id: Optional[str] = Query(None, description="Filter by category"),
    health_issue_id: Optional[str] = Query(None, description="Filter by health issue"),
    q: Optional[str] = Query(None, description="Search in public_request_id or name"),
    from_date: Optional[datetime] = Query(None, description="Filter from date"),
    to_date: Optional[datetime] = Query(None, description="Filter to date"),
    mask_pii: bool = Query(True, description="Mask personal information in list view"),
) -> list[ConsultationRequest]:
    """List all consultation requests with optional filters."""
    items = store.list_entities(ENTITY_TYPE)
    results: list[ConsultationRequest] = []

    for item in items:
        # Apply filters
        if status and item.get("status") != status:
            continue
        if doctor_id and item.get("doctor_id") != doctor_id:
            continue
        if category_id and item.get("category_id") != category_id:
            continue
        if health_issue_id and item.get("health_issue_id") != health_issue_id:
            continue
        if q:
            q_lower = q.lower()
            public_id = (item.get("public_request_id") or "").lower()
            name = (item.get("name") or "").lower()
            if q_lower not in public_id and q_lower not in name:
                continue

        # Apply date range filter
        created_at_str = item.get("created_at")
        if created_at_str:
            try:
                created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                if from_date and created_at < from_date:
                    continue
                if to_date and created_at > to_date:
                    continue
            except (ValueError, AttributeError):
                pass

        consultation = _parse_consultation(item)

        # Mask PII in list view
        if mask_pii:
            consultation = consultation.model_copy(update={
                "email": _mask_email(consultation.email),
                "phone": _mask_phone(consultation.phone),
            })

        results.append(consultation)

    # Sort by created_at descending
    results.sort(key=lambda x: x.created_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return results


@router.get("/{entity_id}", response_model=ConsultationRequest)
def get_consultation(entity_id: str) -> ConsultationRequest:
    """Get a single consultation request by ID (full details, no masking)."""
    raw = store.read_entity(ENTITY_TYPE, entity_id)
    if raw is None:
        raise_not_found("Consultation request")
    return _parse_consultation(raw)


@router.get("/by-public-id/{public_request_id}", response_model=ConsultationRequest)
def get_consultation_by_public_id(public_request_id: str) -> ConsultationRequest:
    """Get a consultation request by its public ID."""
    items = store.list_entities(ENTITY_TYPE)
    for item in items:
        if item.get("public_request_id") == public_request_id:
            return _parse_consultation(item)
    raise_not_found("Consultation request")


@router.post("", response_model=ConsultationRequest, status_code=201)
def create_consultation(payload: ConsultationRequestPayload) -> ConsultationRequest:
    """Create a new consultation request."""
    entity_id = str(uuid4())

    # Generate unique public request ID
    existing_public_ids = _get_existing_public_ids()
    public_id = generate_consultation_public_id()
    attempts = 0
    while public_id in existing_public_ids and attempts < 10:
        public_id = generate_consultation_public_id()
        attempts += 1

    now = datetime.now(timezone.utc)
    consultation = ConsultationRequest(
        id=entity_id,
        public_request_id=public_id,
        created_at=now,
        updated_at=now,
        **payload.model_dump(),
    )

    store.create_entity(ENTITY_TYPE, entity_id, consultation.model_dump(mode="json"))
    return consultation


@router.put("/{entity_id}", response_model=ConsultationRequest)
def update_consultation(entity_id: str, payload: ConsultationRequestPayload) -> ConsultationRequest:
    """Update an existing consultation request."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Consultation request")

    current = _parse_consultation(existing)
    consultation = ConsultationRequest(
        id=entity_id,
        public_request_id=current.public_request_id,
        created_at=current.created_at,
        updated_at=datetime.now(timezone.utc),
        **payload.model_dump(),
    )

    store.update_entity(ENTITY_TYPE, entity_id, consultation.model_dump(mode="json"))
    return consultation


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_consultation(entity_id: str) -> DeleteResult:
    """Delete a consultation request."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Consultation request")
    store.delete_entity(ENTITY_TYPE, entity_id)
    return build_delete_result("Consultation request")


@router.post("/{entity_id}/set-status", response_model=ConsultationRequest)
def set_consultation_status(
    entity_id: str,
    new_status: ConsultationStatus = Body(..., embed=True),
) -> ConsultationRequest:
    """Update the status of a consultation request."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Consultation request")

    current = _parse_consultation(existing)
    if current.status == new_status:
        raise_bad_request(f"Consultation is already '{new_status}'")

    consultation = current.model_copy(update={
        "status": new_status,
        "updated_at": datetime.now(timezone.utc)
    })
    store.update_entity(ENTITY_TYPE, entity_id, consultation.model_dump(mode="json"))
    return consultation


@router.patch("/{entity_id}/internal-notes", response_model=ConsultationRequest)
def update_internal_notes(
    entity_id: str,
    internal_notes: str = Body(..., embed=True),
) -> ConsultationRequest:
    """Update only the internal notes for a consultation request."""
    existing = store.read_entity(ENTITY_TYPE, entity_id)
    if existing is None:
        raise_not_found("Consultation request")

    current = _parse_consultation(existing)
    consultation = current.model_copy(update={
        "internal_notes": internal_notes,
        "updated_at": datetime.now(timezone.utc)
    })
    store.update_entity(ENTITY_TYPE, entity_id, consultation.model_dump(mode="json"))
    return consultation
