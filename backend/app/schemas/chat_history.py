from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel
from pydantic import ConfigDict, Field

from .chat import ChatTurn


class HistoryEntry(BaseModel):
    """Frontend-compatible history entry format."""

    id: str
    title: str
    preview: str
    time: str
    is_pinned: bool = False


class ChatHistorySession(BaseModel):
    session_id: str
    title: str
    turns: List[ChatTurn]


class ChatHistoryMessage(BaseModel):
    role: str
    content: str
    created_at: Optional[datetime] = None


class ChatSessionUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(default=None, max_length=80)
    is_pinned: Optional[bool] = None
