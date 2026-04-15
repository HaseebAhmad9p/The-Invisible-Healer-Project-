from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .common import (
    FoodCategoryStatus,
    FoodRelationshipType,
    FoodSymptomRelationshipType,
    HealthIssueStatus,
    ID_PATTERN,
    Metadata,
)


class FoodCategoryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    name: str
    description: str | None = None
    icon: str | None = None
    display_order: int = 0
    status: FoodCategoryStatus = "active"

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("fcat_"):
            raise ValueError("id must start with 'fcat_'")
        suffix = value.removeprefix("fcat_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class FoodCategory(FoodCategoryPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    metadata: Metadata


class NutritionalContext(BaseModel):
    """Flexible nutritional properties for foods."""

    model_config = ConfigDict(extra="allow")

    high_sugar: bool | None = None
    low_sugar: bool | None = None
    inflammatory: bool | None = None
    anti_inflammatory: bool | None = None
    cooling: bool | None = None
    heating: bool | None = None
    high_fiber: bool | None = None
    high_protein: bool | None = None
    low_carb: bool | None = None
    antioxidant_rich: bool | None = None
    probiotic: bool | None = None
    prebiotic: bool | None = None
    hydrating: bool | None = None
    diuretic: bool | None = None
    acidic: bool | None = None
    alkaline: bool | None = None


class HealthIssueFoodLinkInput(BaseModel):
    """Input for linking foods to health issues."""

    model_config = ConfigDict(extra="forbid")

    food_id: str
    relationship_type: FoodRelationshipType
    priority: int = Field(default=5, ge=1, le=10)
    reason: str | None = None
    notes: str | None = None
    doc_html: str | None = None
    doc_text: str | None = None


class HealthIssueFoodLink(HealthIssueFoodLinkInput):
    """Full link object with database fields."""

    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    health_issue_id: str
    created_at: datetime | None = None


class FoodSymptomLinkInput(BaseModel):
    """Input for linking foods to symptoms."""

    model_config = ConfigDict(extra="ignore")

    symptom_id: str
    relationship_type: FoodSymptomRelationshipType
    priority: int = Field(default=5, ge=1, le=10)
    reason: str | None = None
    notes: str | None = None
    doc_html: str | None = None
    doc_text: str | None = None


class FoodSymptomLink(FoodSymptomLinkInput):
    """Full link object with database fields."""

    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    food_id: str
    created_at: datetime | None = None


class FoodPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str | None = None
    name: str
    category_id: str | None = None
    overview: str
    content_html: str | None = None
    content_text: str | None = None
    content_json: dict[str, Any] | None = None
    benefits: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    nutritional_context: NutritionalContext = Field(default_factory=NutritionalContext)
    preparation_tips: str | None = None
    serving_suggestions: str | None = None
    tags: list[str] = Field(default_factory=list)
    aliases: list[str] = Field(default_factory=list)
    image_url: str | None = None
    status: HealthIssueStatus = "draft"
    linked_symptoms: list[FoodSymptomLinkInput] = Field(
        default_factory=list,
        description="Symptoms this food affects",
    )

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("food_"):
            raise ValueError("id must start with 'food_'")
        suffix = value.removeprefix("food_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class Food(FoodPayload):
    model_config = ConfigDict(extra="ignore")

    id: str
    metadata: Metadata
    linked_symptoms: list[FoodSymptomLink] = Field(default_factory=list)


__all__ = [
    "Food",
    "FoodCategory",
    "FoodCategoryPayload",
    "FoodPayload",
    "FoodSymptomLink",
    "FoodSymptomLinkInput",
    "HealthIssueFoodLink",
    "HealthIssueFoodLinkInput",
    "NutritionalContext",
]
