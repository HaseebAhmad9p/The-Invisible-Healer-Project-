from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, RootModel


class SymptomQuestionLink(BaseModel):
    """Deprecated: questions are now modeled directly on health issues."""

    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    question_id: str
    priority: int = Field(ge=1)


class SymptomRedFlagLink(BaseModel):
    """Deprecated: legacy symptom-red flag link table."""

    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    red_flag_id: str


class SymptomRemedyLink(BaseModel):
    """Deprecated: legacy symptom-remedy link table."""

    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    remedy_id: str
    priority: int = Field(ge=1)


class SymptomProductLink(BaseModel):
    """Deprecated: legacy symptom-product link table."""

    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    product_id: str
    priority: int = Field(ge=1)


class Links(RootModel[list[dict[str, Any]]]):
    root: list[dict[str, Any]] = Field(default_factory=list)


__all__ = [
    "Links",
    "SymptomProductLink",
    "SymptomQuestionLink",
    "SymptomRedFlagLink",
    "SymptomRemedyLink",
]
