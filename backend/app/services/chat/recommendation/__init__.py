"""
Recommendation package.

Exports the main service and formatting functions.
"""

from .service import RecommendationService, get_recommendation_service
from .formatter import format_recommendation_as_text
from .followup_context import build_followup_context

__all__ = [
    "RecommendationService",
    "get_recommendation_service",
    "format_recommendation_as_text",
    "build_followup_context",
]