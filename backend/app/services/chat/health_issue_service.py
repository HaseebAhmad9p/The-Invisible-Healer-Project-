"""
Health issue service.

Handles health issue search, retrieval, and symptom linking.
"""
import logging
from typing import Optional

from ...orchestrator import get_orchestrator

logger = logging.getLogger(__name__)


def _weight_value(value: object, default: float = 0.5) -> float:
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _normalize_link_questions(link: dict) -> list[dict]:
    raw_questions = link.get("questions") or []
    if not isinstance(raw_questions, list):
        return []

    normalized: list[dict] = []
    for index, question in enumerate(raw_questions):
        if not isinstance(question, dict):
            continue
        question_copy = dict(question)
        order = question_copy.get("order")
        if not isinstance(order, int) or order < 1:
            question_copy["order"] = index + 1
        normalized.append(question_copy)

    normalized.sort(key=lambda question: question.get("order", 9999))
    return normalized


class HealthIssueService:
    """Service for health issue operations."""

    def search(self, query: str) -> Optional[dict]:
        """Search for a health issue by name or alias."""
        if not query or len(query) < 3:
            return None

        orchestrator = get_orchestrator()
        query_lower = query.strip().lower()

        # Skip common greetings and short phrases that aren't health conditions
        skip_words = {"hi", "hello", "hey", "yes", "no", "ok", "okay", "thanks", "thank", "bye", "help"}
        if query_lower in skip_words:
            return None

        try:
            all_issues = orchestrator.get_dataset("health_issues")

            best_match = None
            best_score = 0

            for issue in all_issues:
                score = 0
                name = issue.get("name", "").lower()
                aliases = issue.get("aliases", []) or []

                # Exact name match
                if query_lower == name:
                    return issue

                # Partial name match - only if query is substantial (4+ chars)
                if len(query_lower) >= 4:
                    if query_lower in name or name in query_lower:
                        score = 10

                # Check aliases
                for alias in aliases:
                    alias_lower = alias.lower()
                    if query_lower == alias_lower:
                        return issue
                    # Only partial match aliases if query is substantial
                    if len(query_lower) >= 4 and (query_lower in alias_lower or alias_lower in query_lower):
                        score = max(score, 8)

                # Word-based matching - require 3+ char words
                query_words = query_lower.split()
                for word in query_words:
                    if len(word) >= 3 and word in name:
                        score += 3

                if score > best_score:
                    best_score = score
                    best_match = issue

            if best_score >= 3:
                return best_match

        except Exception as e:
            logger.error(f"Health issue search error: {e}")

        return None

    def find_for_symptoms(self, symptom_ids: list[str]) -> Optional[dict]:
        """Find health issues linked to the given symptoms."""
        if not symptom_ids:
            return None

        orchestrator = get_orchestrator()

        try:
            links = orchestrator.get_dataset("disease_symptoms")
            links = [link for link in links if link.get("symptom_id") in symptom_ids]
            if not links:
                return None

            # Count which disease appears most
            disease_counts: dict[str, int] = {}
            for link in links:
                disease_id = link.get("disease_id")
                if not disease_id:
                    continue
                disease_counts[disease_id] = disease_counts.get(disease_id, 0) + 1

            best_disease_id = max(disease_counts, key=disease_counts.get)

            issue = orchestrator.get_by_id("health_issues", best_disease_id)
            if issue:
                return issue

        except Exception as e:
            logger.error(f"Health issue search for symptoms error: {e}")

        return None

    def get_symptoms(self, health_issue_id: str) -> list[dict]:
        """Get symptoms linked to a health issue, ordered by importance."""
        orchestrator = get_orchestrator()
        try:
            links = orchestrator.get_dataset("disease_symptoms")
            links = [link for link in links if link.get("disease_id") == health_issue_id]
            if not links:
                return []

            # Sort by is_hallmark (True first) then by weight (descending)
            sorted_links = sorted(
                links,
                key=lambda x: (not bool(x.get("is_hallmark", False)), -_weight_value(x.get("weight"), 0.0))
            )

            symptoms = orchestrator.get_dataset("symptoms")
            symptoms_map = {s.get("id"): s for s in symptoms}

            result = []
            for link in sorted_links:
                symptom = symptoms_map.get(link["symptom_id"])
                if symptom:
                    symptom_copy = dict(symptom)
                    symptom_copy["weight"] = _weight_value(link.get("weight"), 0.5)
                    symptom_copy["is_hallmark"] = bool(link.get("is_hallmark", False))
                    symptom_copy["typical"] = link.get("typical")
                    symptom_copy["questions"] = _normalize_link_questions(link)
                    result.append(symptom_copy)

            return result

        except Exception as e:
            logger.error(f"Get symptoms for health issue error: {e}")
            return []

    def get_symptom_question_map(self, health_issue_id: str) -> dict[str, list[dict]]:
        """Return health-issue-context questions for each linked symptom."""
        if not health_issue_id:
            return {}
        try:
            orchestrator = get_orchestrator()
            links = orchestrator.get_dataset("disease_symptoms")
            question_map: dict[str, list[dict]] = {}
            for link in links:
                if link.get("disease_id") != health_issue_id:
                    continue
                symptom_id = link.get("symptom_id")
                if not symptom_id:
                    continue
                question_map[symptom_id] = _normalize_link_questions(link)
            return question_map
        except Exception as e:
            logger.error(f"Get symptom question map error: {e}")
            return {}


# Singleton instance
_health_issue_service: Optional[HealthIssueService] = None


def get_health_issue_service() -> HealthIssueService:
    """Get the singleton health issue service instance."""
    global _health_issue_service
    if _health_issue_service is None:
        _health_issue_service = HealthIssueService()
    return _health_issue_service
