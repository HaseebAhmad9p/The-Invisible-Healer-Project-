# backend/app/services/chat/followup/__init__.py
"""
Follow-Up Pipeline Package

Handles follow-up questions after recommendations with a strict pipeline:
1. RESOLVE: Entity name matching (deterministic)
2. PLAN: Route selection with budget (LLM router)
3. EXECUTE: Fetch data with blocks + citations
4. COMPOSE: Final interactive answer (LLM composer)
"""

from .pipeline import (
    build_session_state,
    resolve_entities,
    plan_routes,
    execute_route,
    compose_response,
    process_followup,
)

from .doc_resolver import (
    extract_relevant_snippet,
    get_doc_snippet,
    find_entity_mentions,
    build_simple_entity_answer,
)

__all__ = [
    # Pipeline stages
    "build_session_state",
    "resolve_entities",
    "plan_routes",
    "execute_route",
    "compose_response",
    "process_followup",
    # Doc resolver utilities
    "extract_relevant_snippet",
    "get_doc_snippet",
    "find_entity_mentions",
    "build_simple_entity_answer",
]
