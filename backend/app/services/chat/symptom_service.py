"""
Symptom service.

Handles symptom search and matching operations.
"""
from __future__ import annotations

import logging
from typing import Optional

from ...orchestrator import get_orchestrator

logger = logging.getLogger(__name__)
_STOP_TOKENS = {"a", "an", "and", "for", "have", "hello", "hey", "hi", "i", "my", "of", "the", "with"}


def _normalize_text(value: object) -> str:
    chars = [char if (char.isascii() and (char.isalnum() or char.isspace())) else " " for char in str(value or "").lower()]
    return " ".join("".join(chars).split())


def _tokenize(text: str) -> list[str]:
    return [token for token in _normalize_text(text).split() if len(token) >= 2 and token not in _STOP_TOKENS]


def _candidate_strings(symptom: dict) -> list[str]:
    candidates: list[str] = []
    for raw in [
        symptom.get("name"),
        symptom.get("overview"),
        *(symptom.get("patient_phrases") or []),
        *(symptom.get("synonyms") or []),
    ]:
        normalized = _normalize_text(raw)
        if normalized and normalized not in candidates:
            candidates.append(normalized)
    return candidates


class SymptomService:
    """Service for symptom operations."""

    def search(self, query: str) -> list[dict]:
        """Search for symptoms matching the user's description."""
        query_tokens = _tokenize(query)
        if not query_tokens:
            return []

        orchestrator = get_orchestrator()
        query_token_set = set(query_tokens)
        query_text = " ".join(query_tokens)
        matched_symptoms = []

        try:
            all_symptoms = orchestrator.get_dataset("symptoms")

            for symptom in all_symptoms:
                score = 0.0
                for candidate in _candidate_strings(symptom):
                    candidate_tokens = set(candidate.split())
                    if not candidate_tokens:
                        continue
                    if query_text == candidate:
                        score = max(score, 16.0)
                    if candidate in query_text or query_text in candidate:
                        score = max(score, 12.0)
                    overlap = len(query_token_set & candidate_tokens)
                    if overlap:
                        score = max(score, overlap * 4.0)
                        if candidate_tokens <= query_token_set:
                            score += 2.0

                if score > 0:
                    symptom_copy = dict(symptom)
                    # Symptoms do not carry intake questions directly.
                    symptom_copy["questions"] = []
                    matched_symptoms.append({"symptom": symptom_copy, "score": score})

            matched_symptoms.sort(key=lambda x: x["score"], reverse=True)
            return [m["symptom"] for m in matched_symptoms[:3]]

        except Exception as e:
            logger.error(f"Symptom search error: {e}")
            return []

    def get_current_question(self, session: dict) -> Optional[dict]:
        """Get the current question to ask."""
        symptoms = session.get("matched_symptoms", [])
        symptom_idx = session.get("current_symptom_index", 0)
        question_idx = session.get("current_question_index", 0)

        while symptom_idx < len(symptoms):
            symptom = symptoms[symptom_idx]
            questions = symptom.get("questions", []) or []
            if question_idx < len(questions):
                return {
                    "symptom": symptom,
                    "question": questions[question_idx],
                    "question_index": question_idx,
                    "total_questions": len(questions),
                }
            symptom_idx += 1
            question_idx = 0
            session["current_symptom_index"] = symptom_idx
            session["current_question_index"] = question_idx

        return None

    def process_answer(self, session: dict, answer: str) -> None:
        """Process and store the user's answer."""
        symptoms = session.get("matched_symptoms", [])
        symptom_idx = session.get("current_symptom_index", 0)
        question_idx = session.get("current_question_index", 0)

        if symptom_idx < len(symptoms):
            symptom = symptoms[symptom_idx]
            symptom_id = symptom.get("id", "unknown")
            questions = symptom.get("questions", []) or []

            if question_idx < len(questions):
                question = questions[question_idx]
                question_id = question.get("id", f"q{question_idx}")

                session.setdefault("answers", {})
                session["answers"].setdefault(symptom_id, {})
                session["answers"][symptom_id][question_id] = answer

        session["current_question_index"] = question_idx + 1


# Singleton instance
_symptom_service: Optional[SymptomService] = None


def get_symptom_service() -> SymptomService:
    """Get the singleton symptom service instance."""
    global _symptom_service
    if _symptom_service is None:
        _symptom_service = SymptomService()
    return _symptom_service
