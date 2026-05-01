from __future__ import annotations

from datetime import datetime
import re
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


CATEGORY_ID_PATTERN = re.compile(r"^cat_[a-z0-9_]+$")


class CategoryMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = 1
    last_updated: datetime


class CategoryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    name: str = ""
    description: Optional[str] = None
    parent_category_id: Optional[str] = None
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    content_json: Optional[dict[str, Any]] = None
    status: Optional[str] = None


class Category(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    description: Optional[str] = None
    parent_category_id: Optional[str] = None
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    content_json: Optional[dict[str, Any]] = None
    status: Optional[str] = None
    metadata: CategoryMetadata
