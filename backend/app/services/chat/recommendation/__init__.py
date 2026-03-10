# backend/app/services/chat/recommendation/__init__.py
"""
Recommendation System Package

Handles product and remedy recommendations based on health issues and symptoms.
Uses a 4-layer architecture for structured recommendations.
"""

from .service import RecommendationService, get_recommendation_service
from .builder import build_recommendation_panel, format_recommendation_as_text, build_followup_context

__all__ = [
    # Main service
    "RecommendationService",
    "get_recommendation_service",
    # Builder functions
    "build_recommendation_panel",
    "format_recommendation_as_text",
    "build_followup_context",
]
