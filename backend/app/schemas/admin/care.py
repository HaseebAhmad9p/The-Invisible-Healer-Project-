from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .common import (
    AnonymousSubmissionStatus,
    AnonymousSubmissionType,
    ConsultationStatus,
    ContactMethod,
    DoctorStatus,
    ID_PATTERN,
    validate_url,
)


class DoctorPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    full_name: str
    display_name: str | None = None
    photo_url: str | None = None
    credentials: str | None = None
    bio: str | None = None
    specialty_category_ids: list[str] = Field(default_factory=list)
    health_issue_ids: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    country: str | None = None
    city: str | None = None
    consultation_modes: list[str] = Field(default_factory=list)
    consultation_fee_note: str | None = None
    booking_url: str | None = None
    license_number: str | None = None
    license_region: str | None = None
    years_experience: int | None = None
    status: DoctorStatus = "active"
    is_featured: bool = False
    sort_order: int = 0

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("doc_"):
            raise ValueError("id must start with 'doc_'")
        suffix = value.removeprefix("doc_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value

    @field_validator("photo_url", "booking_url")
    @classmethod
    def validate_doctor_urls(cls, value: str | None) -> str | None:
        return validate_url(value, "URL")


class Doctor(DoctorPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ConsultationRequestPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ConsultationStatus = "created"
    preferred_contact_method: ContactMethod | None = None
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    timezone: str | None = None
    preferred_datetime: datetime | None = None
    notes: str | None = None
    category_id: str | None = None
    health_issue_id: str | None = None
    symptom_ids: list[str] = Field(default_factory=list)
    doctor_id: str | None = None
    consent_to_store_data: bool = False
    internal_notes: str | None = None

    @field_validator("status", mode="before")
    @classmethod
    def normalize_consultation_status(cls, value: str | None) -> str:
        if value is None:
            return "created"
        normalized = str(value).strip().lower()
        legacy_map = {
            "new": "created",
            "triaged": "scheduled",
            "closed": "completed",
            "spam": "cancelled",
        }
        mapped = legacy_map.get(normalized, normalized)
        allowed = {"created", "scheduled", "cancelled", "appeared", "completed"}
        if mapped not in allowed:
            raise ValueError("status must be one of: created, scheduled, cancelled, appeared, completed")
        return mapped


class ConsultationRequest(ConsultationRequestPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    public_request_id: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class AnonymousSubmissionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: AnonymousSubmissionType
    content: str
    related_health_issue_ids: list[str] = Field(default_factory=list)
    related_symptom_ids: list[str] = Field(default_factory=list)
    contact_email: str | None = None
    consent: bool = False
    status: AnonymousSubmissionStatus = "new"
    admin_notes: str | None = None


class AnonymousSubmission(AnonymousSubmissionPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


__all__ = [
    "AnonymousSubmission",
    "AnonymousSubmissionPayload",
    "ConsultationRequest",
    "ConsultationRequestPayload",
    "Doctor",
    "DoctorPayload",
]
