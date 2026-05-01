# backend/app/services/chat/followup/__init__.py
"""Follow-up entity helpers used by guided flows."""

from .doc_resolver import (
    extract_relevant_snippet,
    get_doc_snippet,
    find_entity_mentions,
    build_simple_entity_answer,
)

__all__ = [
    "extract_relevant_snippet",
    "get_doc_snippet",
    "find_entity_mentions",
    "build_simple_entity_answer",
]
