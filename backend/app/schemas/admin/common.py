from __future__ import annotations

from datetime import datetime
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

URL_PATTERN = re.compile(r"^https?://[^\s<>\"']+$", re.IGNORECASE)
ID_PATTERN = re.compile(r"^[a-z0-9_]+$")

HealthIssueStatus = Literal["draft", "published", "deprecated"]
SeverityClass = Literal["mild", "moderate", "severe", "critical"]
RedFlagUrgency = Literal["urgent", "emergency", "clinician_soon"]
FoodRelationshipType = Literal["include", "avoid"]
FoodSymptomRelationshipType = Literal["helps", "worsens"]
FoodCategoryStatus = Literal["active", "deprecated"]
QuestionType = Literal[
    "yes_no",
    "single_choice",
    "multi_choice",
    "scale_1_5",
    "scale_1_10",
    "duration",
    "numeric",
    "free_text",
]
Typicality = Literal["common", "less_common"]
RemedyActionType = Literal[
    "oral",
    "topical",
    "rest",
    "hydration",
    "diet",
    "exercise",
    "monitoring",
    "breathing",
    "other",
]
BlogPostStatus = Literal["draft", "published", "archived"]
BlogPostVisibility = Literal["public", "unlisted"]
VideoStatus = Literal["draft", "published", "archived"]
VideoSourceType = Literal["youtube", "vimeo", "self_hosted"]
DoctorStatus = Literal["active", "inactive"]
ConsultationStatus = Literal["created", "scheduled", "cancelled", "appeared", "completed"]
ContactMethod = Literal["email", "phone", "whatsapp", "none"]
AnonymousSubmissionType = Literal["story", "feedback", "correction"]
AnonymousSubmissionStatus = Literal["new", "reviewed", "approved", "rejected"]
FollowUpAction = Literal["reply", "restart_flow", "reset"]


def validate_url(value: Optional[str], field_name: str = "URL") -> Optional[str]:
    """Validate that a URL is safe (http/https only)."""
    if value is None or value == "":
        return value
    if not URL_PATTERN.match(value):
        raise ValueError(f"{field_name} must be a valid http or https URL")

    lower_value = value.lower()
    if "javascript:" in lower_value or "data:" in lower_value:
        raise ValueError(f"{field_name} contains unsafe content")
    return value


class Metadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = 1
    last_updated: datetime


class DeleteResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str
    references: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


__all__ = [
    "AnonymousSubmissionStatus",
    "AnonymousSubmissionType",
    "BlogPostStatus",
    "BlogPostVisibility",
    "ConsultationStatus",
    "ContactMethod",
    "DeleteResult",
    "DoctorStatus",
    "FollowUpAction",
    "FoodCategoryStatus",
    "FoodRelationshipType",
    "FoodSymptomRelationshipType",
    "HealthIssueStatus",
    "ID_PATTERN",
    "Metadata",
    "QuestionType",
    "RedFlagUrgency",
    "RemedyActionType",
    "SeverityClass",
    "Typicality",
    "URL_PATTERN",
    "VideoSourceType",
    "VideoStatus",
    "validate_url",
]
