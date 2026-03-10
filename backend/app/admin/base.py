"""Base utilities for admin CRUD operations.

This module provides reusable utilities to eliminate code duplication
across entity route files.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Callable, TypeVar

from fastapi import HTTPException, status
from pydantic import BaseModel, ValidationError

from typing import Protocol


class StoreProtocol(Protocol):
    """Protocol for store implementations (JsonStore, SupabaseStore)."""
    def read_links(self, filename: str) -> list[dict]: ...
    def write_links(self, filename: str, payload: list[dict]) -> None: ...
    def list_entities(self, entity_type: str) -> list[dict]: ...


T = TypeVar("T", bound=BaseModel)

# =============================================================================
# STANDARDIZED ERROR RESPONSES
# =============================================================================
# All errors use this format: {"message": str, "details"?: any}


def raise_not_found(entity_type: str) -> None:
    """Raise 404 with standardized message."""
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"message": f"{entity_type} not found"},
    )


def raise_conflict(message: str, existing_id: str | None = None) -> None:
    """Raise 409 with standardized message."""
    detail: dict[str, Any] = {"message": message}
    if existing_id:
        detail["existing_id"] = existing_id
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def raise_bad_request(message: str, details: Any = None) -> None:
    """Raise 400 with standardized message."""
    detail: dict[str, Any] = {"message": message}
    if details:
        detail["details"] = details
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def raise_validation_error(entity_type: str, errors: list[dict]) -> None:
    """Raise 500 for data corruption with standardized message."""
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail={"message": f"Invalid {entity_type} data", "errors": errors},
    )


# =============================================================================
# PARSING UTILITIES
# =============================================================================


def parse_entity(model_class: type[T], raw: dict, entity_type: str) -> T:
    """Parse raw dict into Pydantic model with standardized error handling."""
    try:
        return model_class.model_validate(raw)
    except ValidationError as exc:
        raise_validation_error(entity_type, exc.errors())
        raise  # unreachable but makes type checker happy


def parse_entity_list(model_class: type[T], raw_list: list[dict], entity_type: str) -> list[T]:
    """Parse list of raw dicts into Pydantic models."""
    try:
        return [model_class.model_validate(item) for item in raw_list]
    except ValidationError as exc:
        raise_validation_error(entity_type, exc.errors())
        raise


# =============================================================================
# TEXT CLEANING UTILITIES
# =============================================================================


def clean_optional_text(value: str | None) -> str | None:
    """Clean optional text field: strip whitespace, return None if empty."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def clean_text_list(values: list[str]) -> list[str]:
    """Clean list of strings: strip whitespace, remove empty values."""
    return [value.strip() for value in values if value.strip()]


# =============================================================================
# LINK TABLE UTILITIES
# =============================================================================


def remove_links_by_field(
    store: StoreProtocol,
    link_file: str,
    field_name: str,
    field_value: str,
) -> None:
    """Remove all links matching a field value from a link file."""
    raw_links = store.read_links(link_file)
    remaining = [link for link in raw_links if link.get(field_name) != field_value]
    store.write_links(link_file, remaining)


def cleanup_entity_links(
    store: StoreProtocol,
    entity_id: str,
    link_configs: list[tuple[str, str]],
) -> None:
    """Remove all links for an entity from multiple link files.

    Args:
        store: JsonStore instance
        entity_id: The entity ID being deleted
        link_configs: List of (link_file, field_name) tuples
    """
    for link_file, field_name in link_configs:
        remove_links_by_field(store, link_file, field_name, entity_id)


# Link cleanup configurations for each entity type
SYMPTOM_LINK_CLEANUP = [
    ("symptom_questions.json", "symptom_id"),
    ("symptom_red_flags.json", "symptom_id"),
    ("symptom_remedies.json", "symptom_id"),
    ("symptom_products.json", "symptom_id"),
]

QUESTION_LINK_CLEANUP = [
    ("symptom_questions.json", "question_id"),
]

RED_FLAG_LINK_CLEANUP = [
    ("symptom_red_flags.json", "red_flag_id"),
]

REMEDY_LINK_CLEANUP = [
    ("symptom_remedies.json", "remedy_id"),
]

PRODUCT_LINK_CLEANUP = [
    ("symptom_products.json", "product_id"),
]

HEALTH_ISSUE_LINK_CLEANUP = [
    ("disease_symptoms.json", "disease_id"),
    ("health_issue_foods.json", "health_issue_id"),
]

FOOD_LINK_CLEANUP = [
    ("food_symptoms.json", "food_id"),
    ("health_issue_foods.json", "food_id"),
]


# =============================================================================
# METADATA UTILITIES
# =============================================================================


def create_metadata(version: int = 1) -> dict[str, Any]:
    """Create new metadata with version 1."""
    return {
        "version": version,
        "last_updated": datetime.utcnow().isoformat(),
    }


def increment_metadata(current_version: int) -> dict[str, Any]:
    """Create updated metadata with incremented version."""
    return {
        "version": current_version + 1,
        "last_updated": datetime.utcnow().isoformat(),
    }


def build_delete_result(
    entity_label: str,
    references: list[str] | None = None,
    notes: list[str] | None = None,
) -> dict[str, Any]:
    """Build a standardized delete response with a disclaimer."""
    refs = references or []
    notes_list = notes or []
    if refs:
        message = f"Deleted {entity_label}. Removed {len(refs)} reference(s)."
    else:
        message = f"Deleted {entity_label}."
    if notes_list:
        message = f"{message} " + " ".join(notes_list)
    return {
        "message": message,
        "references": refs,
        "notes": notes_list,
    }
