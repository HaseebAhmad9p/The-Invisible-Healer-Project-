from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Literal

from openai import OpenAI

from ...core.config import get_settings
from ...schemas.chat import ChatTurn
from ..rag import RagSearchResult, search_rag_chunks

logger = logging.getLogger(__name__)

IntentName = Literal[
    "basic_qa",
    "start_guided_health_issue_flow",
    "start_symptom_flow",
    "continue_existing_flow",
    "post_recommendation_followup",
    "emergency_or_red_flag",
    "clarify",
]

GUIDED_TRACKS = {"health_issue", "derived_health_issue", "symptom"}
REMOVED_INFO_TRACKS = {"product", "remedy", "food"}


@dataclass(frozen=True, slots=True)
class ChatIntent:
    intent: IntentName
    confidence: float = 0.0
    entity_type: str | None = None
    entity_name: str | None = None
    reason: str = ""
    should_start_flow: bool = False
    clarifying_question: str | None = None
    rag_evidence: list[dict] = field(default_factory=list)
    raw: dict = field(default_factory=dict)


def has_active_guided_flow(session: dict) -> bool:
    from .guided_intake import intake_state
    intake = intake_state(session)
    if intake:
        return intake.get("status") == "asking"
    return session.get("case") == 1 and str(session.get("case_1_track") or "") in GUIDED_TRACKS


def has_removed_info_flow(session: dict) -> bool:
    return session.get("case") == 1 and str(session.get("case_1_track") or "") in REMOVED_INFO_TRACKS


def clear_removed_info_flow(session: dict) -> None:
    if not has_removed_info_flow(session):
        return
    for key in (
        "case",
        "case_1_track",
        "product",
        "product_id",
        "remedy",
        "remedy_id",
        "food",
        "food_id",
        "state",
    ):
        session.pop(key, None)


def _recent_history(chat_turns: list[ChatTurn], limit: int = 6) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for turn in chat_turns[-limit:]:
        role = getattr(turn, "role", "")
        content = " ".join(str(getattr(turn, "content", "") or "").split())
        if role in {"user", "assistant"} and content:
            items.append({"role": role, "content": content[:1000]})
    return items


def _coerce_intent(value: object) -> IntentName:
    allowed = {
        "basic_qa",
        "start_guided_health_issue_flow",
        "start_symptom_flow",
        "continue_existing_flow",
        "post_recommendation_followup",
        "emergency_or_red_flag",
        "clarify",
    }
    text = str(value or "").strip()
    return text if text in allowed else "basic_qa"  # default to Q&A, not guided flow


def _retrieve_intent_evidence(user_message: str) -> list[RagSearchResult]:
    try:
        return search_rag_chunks(
            user_message,
            match_count=6,
            match_threshold=0.45,
            filter_metadata={"visibility": "public"},
            collapse_parent=True,
        )
    except Exception:
        logger.exception("Intent evidence retrieval failed; continuing with LLM-only routing")
        return []


def _evidence_payload(results: list[RagSearchResult]) -> list[dict]:
    payload: list[dict] = []
    for result in results[:6]:
        metadata = result.metadata if isinstance(result.metadata, dict) else {}
        payload.append(
            {
                "title": result.title,
                "source_path": result.source_path,
                "parent_source_path": result.parent_source_path or result.source_path,
                "source_type": result.source_type,
                "source_id": result.source_id,
                "chunk_type": result.chunk_type,
                "relation_type": result.relation_type,
                "similarity": result.similarity,
                "chunk_strategy": result.chunk_strategy,
                "entity_name": metadata.get("entity_name") or metadata.get("health_issue_name") or metadata.get("symptom_name"),
                "health_issue_id": metadata.get("health_issue_id"),
                "symptom_id": metadata.get("symptom_id"),
                "product_id": metadata.get("product_id"),
                "remedy_id": metadata.get("remedy_id"),
                "food_id": metadata.get("food_id"),
            }
        )
    return payload


def _parse_router_payload(content: str) -> dict:
    cleaned = (content or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    try:
        payload = json.loads(cleaned)
        return payload if isinstance(payload, dict) else {}
    except json.JSONDecodeError:
        logger.warning("Intent router returned non-JSON content")
        return {}


def classify_chat_intent(
    *,
    user_message: str,
    session: dict,
    chat_turns: list[ChatTurn],
    explicit_action: str | None = None,
) -> ChatIntent:
    from .guided_intake import intake_state, normalized, reported_entity
    text = normalized(user_message)
    urgent_reports = ("i cannot breathe", "i can t breathe", "i have severe chest pain", "i have crushing chest pain",
                      "i am having chest pain", "i am going to kill myself", "i want to kill myself", "i took an overdose")
    if any(phrase in text for phrase in urgent_reports):
        return ChatIntent(intent="emergency_or_red_flag",confidence=1.0,reason="urgent_personal_report")
    intake = intake_state(session)
    if intake and (intake.get("status") == "asking" or text in {"reset", "start over", "restart questionnaire"}):
        return ChatIntent(intent="continue_existing_flow",confidence=1.0,reason="guided_intake_in_progress")
    reported = reported_entity(user_message,explicit=explicit_action == "start_guided_care")
    if reported:
        table,entity = reported
        return ChatIntent(intent="start_guided_health_issue_flow" if table == "health_issues" else "start_symptom_flow",
                          confidence=1.0,entity_type=table,entity_name=entity["name"],should_start_flow=True,reason="reported_library_condition")
    if explicit_action == "start_guided_care":
        return ChatIntent(
            intent="start_guided_health_issue_flow",
            confidence=1.0,
            should_start_flow=True,
            reason="explicit_user_action",
        )

    settings = get_settings()
    if not settings.OPENAI_API_KEY:
        if has_active_guided_flow(session):
            return ChatIntent(intent="continue_existing_flow", confidence=0.0, reason="missing_openai_key_active_flow")
        if str(session.get("state") or "") in {"awaiting_followup", "recommendation_done", "completed"}:
            return ChatIntent(intent="post_recommendation_followup", confidence=0.0, reason="missing_openai_key_followup")
        return ChatIntent(intent="basic_qa", confidence=0.0, reason="missing_openai_key")

    evidence_results = _retrieve_intent_evidence(user_message)
    evidence = _evidence_payload(evidence_results)

    try:
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=settings.LLM_MODEL or "gpt-4o-mini",
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Classify the user's intent for a health chatbot. "
                        "Return JSON only with keys: intent, confidence, entity_type, entity_name, "
                        "should_start_flow, clarifying_question, reason. "
                        "Use retrieval_evidence as grounding for entity type/name, but classify the user's intent from the message. "
                        "Use continue_existing_flow when the session already has an active guided flow and the user is answering or continuing that flow. "
                        "Use post_recommendation_followup when the session state is awaiting_followup, recommendation_done, or completed and the user asks about the recommendation. "
                        "Use basic_qa for educational questions about health issues, symptoms, products, remedies, foods, ingredients, or relationships. "
                        "Use start_guided_health_issue_flow when the user personally reports a disease or condition, including 'I have diabetes', or asks for a care interview. "
                        "Use start_symptom_flow only when the user reports symptoms and wants help assessing what to do. "
                        "A disease or symptom name by itself starts intake. Explicit educational questions such as 'what is X' are basic_qa. "
                        "Do not start product, remedy, or food flows; those are basic_qa. "
                        "Use emergency_or_red_flag if the message appears urgent, dangerous, suicidal, severe, sudden, or needs emergency medical attention. "
                        "Use clarify for pure greetings, vague messages, or when you need the user to choose general information versus guided care. "
                        "When uncertain, choose basic_qa or clarify, not guided flow."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "latest_user_message": user_message,
                            "session": {
                                "case": session.get("case"),
                                "case_1_track": session.get("case_1_track"),
                                "state": session.get("state"),
                            },
                            "recent_history": _recent_history(chat_turns),
                            "retrieval_evidence": evidence,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            timeout=12,
        )
        payload = _parse_router_payload(response.choices[0].message.content or "")
        intent = _coerce_intent(payload.get("intent"))
        confidence = float(payload.get("confidence") or 0.0)
        should_start = bool(payload.get("should_start_flow")) or intent in {
            "start_guided_health_issue_flow",
            "start_symptom_flow",
        }
        return ChatIntent(
            intent=intent,
            confidence=max(0.0, min(confidence, 1.0)),
            entity_type=str(payload.get("entity_type") or "").strip() or None,
            entity_name=str(payload.get("entity_name") or "").strip() or None,
            should_start_flow=should_start,
            clarifying_question=str(payload.get("clarifying_question") or "").strip() or None,
            reason=str(payload.get("reason") or "").strip(),
            rag_evidence=evidence,
            raw=payload,
        )
    except Exception:
        logger.exception("Intent router failed; defaulting to basic_qa")
        return ChatIntent(intent="basic_qa", confidence=0.0, reason="router_error", rag_evidence=evidence)
