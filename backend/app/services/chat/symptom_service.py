"""
Symptom service.

Handles symptom search and matching operations.
"""
import logging
from typing import Optional

from ...orchestrator import get_orchestrator

logger = logging.getLogger(__name__)


class SymptomService:
    """Service for symptom operations."""

    def search(self, query: str) -> list[dict]:
        """Search for symptoms matching the user's description."""
        if not query or len(query) < 2:
            return []

        orchestrator = get_orchestrator()
        terms = query.strip().lower().split()
        matched_symptoms = []

        try:
            all_symptoms = orchestrator.get_dataset("symptoms")

            for symptom in all_symptoms:
                score = 0
                name = symptom.get("name", "").lower()
                overview = symptom.get("overview", "").lower()
                phrases = symptom.get("patient_phrases", []) or []
                synonyms = symptom.get("synonyms", []) or []

                for term in terms:
                    if term in name:
                        score += 10
                    if term in overview:
                        score += 5
                    for phrase in phrases:
                        if term in phrase.lower():
                            score += 8
                    for synonym in synonyms:
                        if term in synonym.lower():
                            score += 7

                if score > 0:
                    symptom_copy = dict(symptom)
                    # Intake questions are sourced from health-issue symptom links, not raw symptom entities.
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

        if symptom_idx >= len(symptoms):
            return None

        symptom = symptoms[symptom_idx]
        questions = symptom.get("questions", []) or []

        if question_idx >= len(questions):
            session["current_symptom_index"] = symptom_idx + 1
            session["current_question_index"] = 0
            return self.get_current_question(session)

        return {
            "symptom": symptom,
            "question": questions[question_idx],
            "question_index": question_idx,
            "total_questions": len(questions),
        }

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

                if symptom_id not in session["answers"]:
                    session["answers"][symptom_id] = {}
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
