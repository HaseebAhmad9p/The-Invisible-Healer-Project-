from __future__ import annotations
from datetime import datetime
import re
from typing import List, Optional, Union
from pydantic import BaseModel, ConfigDict, Field

RED_FLAG_ID_PATTERN = re.compile(r"^rf_[a-z0-9_]+$")

class RedFlagMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = 1
    last_updated: datetime

class SymptomLinkInfo(BaseModel):
    """Link information for connecting red flags to symptoms"""
    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    priority: Optional[int] = Field(None, ge=1, description="Relevance ranking (1 = most relevant)")
    notes: Optional[str] = Field(None, description="Optional context for this link")

class RedFlagTrigger(BaseModel):
    """Conditions that trigger a red flag"""
    model_config = ConfigDict(extra="ignore")  # Allow extra fields for legacy data

    question_path: Optional[str] = Field(None, description="Path to question, e.g., 'sym_headache.q2'")
    expected_value: Optional[Union[str, bool, int, float]] = None
    condition: Optional[str] = None  # Allow any condition string for flexibility
    # Legacy fields (kept for backward compatibility)
    value: Optional[Union[str, bool, int, float]] = None
    unit: Optional[str] = None

class RedFlagPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    name: str = ""
    category_id: str = ""
    urgency: str = ""
    message: str = ""
    triggers: List[RedFlagTrigger] = Field(default_factory=list)
    linked_symptoms: List[SymptomLinkInfo] = Field(default_factory=list, description="Symptoms this red flag is linked to")

class RedFlag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    category_id: str
    urgency: str
    message: str
    triggers: List[RedFlagTrigger] = Field(default_factory=list)
    linked_symptoms: List[SymptomLinkInfo] = Field(default_factory=list)
    metadata: RedFlagMetadata
