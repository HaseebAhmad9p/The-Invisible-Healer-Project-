from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .common import ID_PATTERN, Metadata, RemedyActionType


class RemedyPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str | None = None
    name: str
    category_id: str
    action_type: RemedyActionType
    instructions: str
    content_html: str | None = None
    content_text: str | None = None
    content_json: dict[str, Any] | None = None
    dosage_amount: str | None = None
    duration: str | None = None
    warnings: list[str] = Field(default_factory=list)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("rem_"):
            raise ValueError("id must start with 'rem_'")
        suffix = value.removeprefix("rem_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class Remedy(RemedyPayload):
    model_config = ConfigDict(extra="ignore")

    id: str
    metadata: Metadata


__all__ = [
    "Remedy",
    "RemedyPayload",
]
