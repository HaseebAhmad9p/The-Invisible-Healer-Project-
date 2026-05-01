"""
Health issue service.

Handles health issue search, retrieval, and symptom linking.
"""
from __future__ import annotations

import logging
from typing import Optional

from ...orchestrator import get_orchestrator

logger = logging.getLogger(__name__)
_SKIP_TOKENS = {
    "a",
    "an",
    "and",
    "are",
    "for",
    "have",
    "hello",
    "hey",
    "hi",
    "i",
    "i'm",
    "im",
    "is",
    "my",
    "of",
    "okay",
    "please",
    "salam",
    "symptom",
    "symptoms",
    "tell",
    "the",
    "what",
    "with",
}


def _weight_value(value: object, default: float = 0.5) -> float:
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _normalize_text(value: object) -> str:
    chars = [char if (char.isascii() and (char.isalnum() or char.isspace())) else " " for char in str(value or "").lower()]
    return " ".join("".join(chars).split())


def _meaningful_tokens(text: str) -> list[str]:
    return [token for token in _normalize_text(text).split() if len(token) >= 3 and token not in _SKIP_TOKENS]


def _issue_candidate_strings(issue: dict) -> list[str]:
    candidates: list[str] = []
    for raw in [issue.get("name"), *(issue.get("aliases") or [])]:
        normalized = _normalize_text(raw)
        if normalized and normalized not in candidates:
            candidates.append(normalized)
    return candidates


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

    def get_by_id(self, health_issue_id: str) -> Optional[dict]:
        """Return a health issue by id."""
        issue_id = str(health_issue_id or "").strip()
        if not issue_id:
            return None
        try:
            return get_orchestrator().get_by_id("health_issues", issue_id)
        except Exception as exc:
            logger.error("Health issue get_by_id error: %s", exc)
            return None

    def search(self, query: str) -> Optional[dict]:
        """Search for a health issue by name or alias."""
        query_tokens = _meaningful_tokens(query)
        if not query_tokens:
            return None

        orchestrator = get_orchestrator()
        query_text = " ".join(query_tokens)
        query_token_set = set(query_tokens)

        try:
            all_issues = orchestrator.get_dataset("health_issues")

            best_match = None
            best_score = 0.0

            for issue in all_issues:
                score = 0.0
                for candidate in _issue_candidate_strings(issue):
                    candidate_tokens = set(candidate.split())
                    if not candidate_tokens:
                        continue

                    if query_text == candidate:
                        return issue

                    if candidate in query_text or query_text in candidate:
                        score = max(score, 12.0 if len(candidate_tokens) == 1 else 14.0)

                    overlap = len(query_token_set & candidate_tokens)
                    if overlap:
                        score = max(score, overlap * 4.0)
                        if candidate_tokens <= query_token_set:
                            score += 3.0

                if score > best_score:
                    best_score = score
                    best_match = issue

            if best_score >= 4:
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

            issue = self.get_by_id(best_disease_id)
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
