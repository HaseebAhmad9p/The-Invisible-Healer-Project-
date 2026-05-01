from __future__ import annotations

import logging
from typing import Any

from ..rag import RagAnswer, answer_basic_question
from .recommendation import get_recommendation_service

logger = logging.getLogger(__name__)


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _names(items: list[dict], *keys: str, limit: int = 8) -> list[str]:
    out: list[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        for key in keys:
            value = _clean_text(item.get(key))
            if value and value not in out:
                out.append(value)
                break
        if len(out) >= limit:
            break
    return out


def _recommendation_names(panel: dict[str, Any]) -> dict[str, list[str]]:
    recommendations = panel.get("layer_3_recommendations") or {}
    baseline_products = recommendations.get("baseline_products") or []
    baseline_remedies = recommendations.get("remedies") or []
    symptom_targeted = recommendations.get("symptom_targeted") or []
    foods = recommendations.get("foods") or {}

    products = _names(baseline_products, "product_name", "name", "product_id")
    remedies = _names(baseline_remedies, "remedy_name", "name", "remedy_id")
    symptoms = []

    for item in symptom_targeted:
        if not isinstance(item, dict):
            continue
        symptom_name = _clean_text(item.get("symptom_name"))
        if symptom_name and symptom_name not in symptoms:
            symptoms.append(symptom_name)
        products.extend(
            name for name in _names(item.get("recommended_products") or [], "product_name", "name", "product_id")
            if name not in products
        )
        remedies.extend(
            name for name in _names(item.get("recommended_remedies") or [], "remedy_name", "name", "remedy_id")
            if name not in remedies
        )

    return {
        "symptoms": symptoms[:8],
        "products": products[:10],
        "remedies": remedies[:10],
        "foods_to_include": _names(foods.get("foods_to_include") or [], "food_name", "name", "food_id", limit=8),
        "foods_to_avoid": _names(foods.get("foods_to_avoid") or [], "food_name", "name", "food_id", limit=8),
    }


def _answer_trace(session: dict) -> list[str]:
    trace = []
    for item in session.get("question_decision_trace") or []:
        if not isinstance(item, dict):
            continue
        question = _clean_text(item.get("question_text"))
        answer = _clean_text(item.get("answer"))
        entity = _clean_text(item.get("entity_name"))
        if question and answer:
            prefix = f"{entity}: " if entity else ""
            trace.append(f"{prefix}{question} -> {answer}")
        if len(trace) >= 6:
            break
    return trace


def _build_guided_query(session: dict, panel: dict[str, Any]) -> str:
    context = panel.get("layer_1_context") or {}
    logic = panel.get("layer_2_logic") or {}
    safety = panel.get("layer_4_safety") or {}
    rec_names = _recommendation_names(panel)

    track = _clean_text(session.get("case_1_track")) or "health_issue"
    topic = _clean_text(context.get("condition_name")) or _clean_text((session.get("health_issue") or {}).get("name"))
    confirmed_symptoms = [
        _clean_text(item)
        for item in (logic.get("confirmed_symptom_names") or rec_names["symptoms"])
        if _clean_text(item)
    ]

    lines = [
        "Use the knowledge-library chunks to answer this completed guided-care result.",
        f"Guided flow: {track}",
        f"Primary topic: {topic or 'unknown'}",
    ]
    if confirmed_symptoms:
        lines.append(f"Confirmed symptoms: {', '.join(confirmed_symptoms[:8])}")
    if rec_names["products"]:
        lines.append(f"Products in the recommendation: {', '.join(rec_names['products'])}")
    if rec_names["remedies"]:
        lines.append(f"Remedies in the recommendation: {', '.join(rec_names['remedies'])}")
    if rec_names["foods_to_include"]:
        lines.append(f"Foods to include: {', '.join(rec_names['foods_to_include'])}")
    if rec_names["foods_to_avoid"]:
        lines.append(f"Foods to avoid: {', '.join(rec_names['foods_to_avoid'])}")

    answers = _answer_trace(session)
    if answers:
        lines.append("Relevant user answers: " + " | ".join(answers))

    red_flags = []
    if safety.get("has_red_flags"):
        for item in safety.get("red_flags") or []:
            text = _clean_text(item.get("message")) if isinstance(item, dict) else _clean_text(item)
            if text:
                red_flags.append(text)
    if red_flags:
        lines.append("Safety notes from the guided flow: " + " | ".join(red_flags[:4]))

    lines.append(
        "Answer task: give a concise, intelligent summary explaining what the chunks say about the "
        "topic, why the listed recommendations relate to the symptoms or health issue, and any important "
        "safety notes found in the chunks. Do not invent facts or dosing that is not in the chunks."
    )
    return "\n".join(lines)


def _citation_payload(answer: RagAnswer) -> list[dict[str, Any]]:
    return [citation.to_dict() for citation in answer.citations]


def build_guided_recommendation_answer(session: dict) -> RagAnswer | None:
    try:
        panel = get_recommendation_service().get_structured_recommendations(session)
        query = _build_guided_query(session, panel)
        answer = answer_basic_question(query, [])
    except Exception as exc:
        logger.exception("Guided flow RAG answer failed: %s", exc)
        return None

    if not answer or not answer.retrieval_ready or not answer.citations:
        session["guided_rag_ready"] = False
        return answer

    cleaned_answer = _clean_text(answer.answer)
    if not cleaned_answer:
        return None

    citations = _citation_payload(answer)
    session["guided_rag_ready"] = True
    session["guided_rag_recommendation_answer"] = cleaned_answer
    session["guided_rag_recommendation_standalone_question"] = answer.standalone_question
    session["guided_rag_recommendation_citations"] = citations
    session["_response_citations"] = citations
    return answer


def format_guided_recommendation_message(session: dict, fallback_topic: str) -> str:
    answer = build_guided_recommendation_answer(session)
    if answer and answer.retrieval_ready and _clean_text(answer.answer):
        topic = _clean_text(fallback_topic) or "your concern"
        return (
            f"I prepared your recommendation for **{topic}** using the knowledge library.\n\n"
            f"{_clean_text(answer.answer)}\n\n"
            "Your prescription preview is ready."
        )

    session.pop("_response_citations", None)
    return (
        "Please wait while I am going to suggest your prescription.\n\n"
        f"Preparing recommendations for **{_clean_text(fallback_topic) or 'your concern'}**..."
    )
