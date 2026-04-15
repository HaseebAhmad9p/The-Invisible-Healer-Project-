from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .clinical import SymptomProductLinkInfo, SymptomRemedyLinkInfo
from .common import FoodRelationshipType, ID_PATTERN, Metadata


class SymptomFoodLinkInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    food_id: str
    relationship_type: FoodRelationshipType
    priority: int = Field(default=5, ge=1, le=10)
    reason: str | None = None
    notes: str | None = None
    doc_html: str | None = None
    doc_text: str | None = None


class SymptomFoodLink(SymptomFoodLinkInput):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    symptom_id: str
    created_at: datetime | None = None


class SymptomPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str | None = None
    name: str
    overview: str
    content_html: str | None = None
    content_text: str | None = None
    content_json: dict[str, Any] | None = None
    category_id: str
    patient_phrases: list[str] = Field(default_factory=list)
    synonyms: list[str] = Field(default_factory=list)
    baseline_priority: int | None = None
    linked_products: list[SymptomProductLinkInfo] = Field(default_factory=list)
    linked_remedies: list[SymptomRemedyLinkInfo] = Field(default_factory=list)
    foods_to_include: list[SymptomFoodLinkInput] = Field(default_factory=list)
    foods_to_avoid: list[SymptomFoodLinkInput] = Field(default_factory=list)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("sym_"):
            raise ValueError("id must start with 'sym_'")
        suffix = value.removeprefix("sym_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class Symptom(SymptomPayload):
    model_config = ConfigDict(extra="ignore")

    id: str
    metadata: Metadata
    foods_to_include: list[SymptomFoodLink] = Field(default_factory=list)
    foods_to_avoid: list[SymptomFoodLink] = Field(default_factory=list)


class SymptomSummary(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    category_id: str
    baseline_priority: int | None = None
    linked_product_ids: list[str] = Field(default_factory=list)
    linked_remedy_ids: list[str] = Field(default_factory=list)
    metadata: Metadata


__all__ = [
    "Symptom",
    "SymptomPayload",
    "SymptomSummary",
]
