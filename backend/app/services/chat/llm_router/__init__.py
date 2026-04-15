# backend/app/services/chat/llm_router/__init__.py
"""
LLM Router Package

Provides route definitions, fetchers, and formatters used by the follow-up
pipeline.

Main entry points:
    - fetch_route_data: Fetch data for a specific route
    - format_response: Format fetched data into user-friendly response
"""

from .fetchers import fetch_route_data, _get_dataset, _fetch_by_ids
from .formatters import format_response
from .routes import AVAILABLE_ROUTES, build_route_prompt
from .utils import (
    find_item_by_name,
    find_symptom_by_name,
    find_best_name_match,
    norm_text,
    clean_doc_text,
    summarize_text,
    has_meaningful_text,
)

# Backward compatibility alias (was private in original llm_router.py)
_find_item_by_name = find_item_by_name

__all__ = [
    "fetch_route_data",
    "format_response",
    "AVAILABLE_ROUTES",
    "build_route_prompt",
    "find_item_by_name",
    "find_symptom_by_name",
    "find_best_name_match",
    "norm_text",
    "clean_doc_text",
    "summarize_text",
    "has_meaningful_text",
    "_get_dataset",
    "_fetch_by_ids",
    "_find_item_by_name",
]
