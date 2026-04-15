from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .clinical import (
    BaselineProductDoc,
    BaselineRemedyDoc,
    EmbeddedQuestion,
    ProductIngredientDocs,
    SymptomRemedyDoc,
)
from .common import HealthIssueStatus, ID_PATTERN, Metadata, SeverityClass, Typicality
from .foods import HealthIssueFoodLink, HealthIssueFoodLinkInput


class DiseaseSymptomLinkInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    weight: float = Field(ge=0, le=1)
    is_hallmark: bool = False
    typical: Typicality
    doc_hi_sym_html: str | None = None
    doc_hi_sym_text: str | None = None
    doc_ingredient_chunks: list[ProductIngredientDocs] = Field(default_factory=list)
    doc_remedy_chunks: list[SymptomRemedyDoc] = Field(default_factory=list)


class DiseaseSymptomLink(DiseaseSymptomLinkInput):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    disease_id: str
    created_at: datetime | None = None


class HealthIssuePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    name: str
    category_id: str
    category_doc_html: str | None = None
    category_doc_text: str | None = None
    why_do_i_have_html: str | None = None
    why_do_i_have_text: str | None = None
    overview: str
    content_html: str | None = None
    content_text: str | None = None
    content_json: dict[str, Any] | None = None
    aliases: list[str] = Field(default_factory=list)
    severity_class: SeverityClass | None = None
    red_flag_ids: list[str] = Field(default_factory=list)
    baseline_product_ids: list[str] = Field(default_factory=list)
    baseline_remedy_ids: list[str] = Field(default_factory=list)
    baseline_product_docs: list[BaselineProductDoc] = Field(default_factory=list)
    baseline_remedy_docs: list[BaselineRemedyDoc] = Field(default_factory=list)
    status: HealthIssueStatus = "draft"
    related_symptoms: list[DiseaseSymptomLinkInput] = Field(default_factory=list)
    questions: list[EmbeddedQuestion] = Field(default_factory=list)
    foods_to_include: list[HealthIssueFoodLinkInput] = Field(default_factory=list)
    foods_to_avoid: list[HealthIssueFoodLinkInput] = Field(default_factory=list)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("dis_"):
            raise ValueError("id must start with 'dis_'")
        suffix = value.removeprefix("dis_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class HealthIssue(HealthIssuePayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    metadata: Metadata
    related_symptoms: list[DiseaseSymptomLink] = Field(default_factory=list)
    foods_to_include: list[HealthIssueFoodLink] = Field(default_factory=list)
    foods_to_avoid: list[HealthIssueFoodLink] = Field(default_factory=list)


class HealthIssueSummary(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    category_id: str
    status: HealthIssueStatus = "draft"
    metadata: Metadata


__all__ = [
    "DiseaseSymptomLink",
    "DiseaseSymptomLinkInput",
    "HealthIssue",
    "HealthIssuePayload",
    "HealthIssueSummary",
]
