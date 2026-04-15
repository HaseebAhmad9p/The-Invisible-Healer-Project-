from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .common import ID_PATTERN, Metadata


class ProductFormulationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ingredient: str
    amount: str


class ProductFlags(BaseModel):
    model_config = ConfigDict(extra="forbid")

    educational_only: bool = False
    rx_reference: bool = False


class ProductPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str | None = None
    name: str
    category_id: str
    brand: str | None = None
    npn: str | None = None
    content_html: str | None = None
    content_text: str | None = None
    content_json: dict[str, Any] | None = None
    image_urls: list[str] = Field(default_factory=list)
    formulation: list[ProductFormulationItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    recommended_dosage: str | None = None
    duration_of_use: str | None = None
    directions: str | None = None
    flags: ProductFlags = Field(default_factory=ProductFlags)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("prod_"):
            raise ValueError("id must start with 'prod_'")
        suffix = value.removeprefix("prod_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class Product(ProductPayload):
    model_config = ConfigDict(extra="ignore")

    id: str
    metadata: Metadata


__all__ = [
    "Product",
    "ProductFlags",
    "ProductFormulationItem",
    "ProductPayload",
]
