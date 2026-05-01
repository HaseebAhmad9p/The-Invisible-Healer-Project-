from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .common import FollowUpAction


class FollowUpResult(BaseModel):
    """
    Used by the follow-up handler after recommendations.
    - reply: send bot_response as normal
    - restart_flow: treat message as a new symptom input
    - reset: clear session and start fresh
    """

    model_config = ConfigDict(extra="forbid")

    action: FollowUpAction = "reply"
    bot_response: str | None = None
    followup_suggestions: list[str] = Field(default_factory=list)
    citations: list[dict[str, Any]] = Field(default_factory=list)


class FollowupPolicyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_depth: int = Field(18, ge=1, le=50)
    target_word_limit: int = Field(300, ge=120, le=350)
    hard_word_limit: int = Field(350, ge=120, le=350)
    enable_clarifying_fallback: bool = True
    enable_repeat_escalation: bool = True
    enable_suggestions: bool = True
    updated_at: datetime | None = None


class FollowupPolicyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_depth: int | None = Field(None, ge=1, le=50)
    target_word_limit: int | None = Field(None, ge=120, le=350)
    hard_word_limit: int | None = Field(None, ge=120, le=350)
    enable_clarifying_fallback: bool | None = None
    enable_repeat_escalation: bool | None = None
    enable_suggestions: bool | None = None


__all__ = [
    "FollowUpResult",
    "FollowupPolicyConfig",
    "FollowupPolicyUpdate",
]
