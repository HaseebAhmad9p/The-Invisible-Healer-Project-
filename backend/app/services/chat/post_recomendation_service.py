"""
Post-recommendation follow-up handling.

Follow-up answers now use the same RAG path as basic Q&A. Intent/routing is
handled by the model router before this module is called; this file keeps only
session guardrails, repeat tracking, and suggestion generation.
"""

from __future__ import annotations

import logging
import os

from ...core.blocking_io import run_blocking_io
from ...schemas.admin.runtime import FollowUpResult
from ..runtime_config_service import get_followup_policy
from ..rag import answer_basic_question

logger = logging.getLogger(__name__)

ENABLE_REMEDY_FOLLOWUP = os.getenv("ENABLE_REMEDY_FOLLOWUP", "true").lower() == "true"
FOLLOWUP_MAX_DEPTH = max(1, int(os.getenv("FOLLOWUP_MAX_DEPTH", "40")))
FOLLOWUP_WORD_SOFT_LIMIT = max(120, min(int(os.getenv("FOLLOWUP_MAX_WORDS", "300")), 350))
FOLLOWUP_WORD_HARD_LIMIT = max(
    FOLLOWUP_WORD_SOFT_LIMIT,
    min(int(os.getenv("FOLLOWUP_MAX_WORDS_HARD", "350")), 350),
)
FOLLOWUP_HISTORY_LIMIT = max(20, int(os.getenv("FOLLOWUP_HISTORY_LIMIT", "120")))
FOLLOWUP_REPEAT_KEYS_LIMIT = max(20, int(os.getenv("FOLLOWUP_REPEAT_KEYS_LIMIT", "300")))

_RESET_MESSAGES = {
    "reset",
    "reset chat",
    "start over",
    "restart",
    "new chat",
    "clear session",
}
_REPEAT_STOPWORDS = {
    "a",
    "an",
    "about",
    "can",
    "could",
    "for",
    "kindly",
    "me",
    "my",
    "on",
    "please",
    "tell",
    "the",
    "to",
    "would",
    "you",
}
_MENTION_KEY_MAP = {
    "product_name": "last_mentioned_product",
    "symptom_name": "last_mentioned_symptom",
    "remedy_name": "last_mentioned_remedy",
    "ingredient_name": "last_mentioned_ingredient",
    "food_name": "last_mentioned_food",
}


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _normalized_words(value: object) -> list[str]:
    chars = [char.lower() if (char.isalnum() or char.isspace()) else " " for char in str(value or "")]
    return " ".join("".join(chars).split()).split()


def _normalized_phrase(value: object) -> str:
    return " ".join(_normalized_words(value))


def _word_count(text: str) -> int:
    return len((text or "").strip().split())


def _trim_words(text: str, max_words: int) -> str:
    if max_words <= 0:
        return ""
    words = (text or "").strip().split()
    if len(words) <= max_words:
        return (text or "").strip()
    return " ".join(words[:max_words]).rstrip(" ,.;") + "..."


def _normalize_repeat_key(message: str) -> str:
    words = [word for word in _normalized_words(message) if word not in _REPEAT_STOPWORDS]
    return " ".join(words)


def _is_reset_request(message: str) -> bool:
    normalized = _normalized_phrase(message)
    return normalized in _RESET_MESSAGES


def _ensure_followup_state(session: dict) -> None:
    session.setdefault("followup_turn_count", 0)
    session.setdefault("followup_question_log", [])
    session.setdefault("followup_repeat_map", {})
    session.setdefault("followup_last_intent", None)
    session.setdefault("followup_last_route", None)
    session.setdefault("followup_closed", False)
    session.setdefault("last_mentioned_entities", {})
    session.setdefault("last_mentioned_product", None)
    session.setdefault("last_mentioned_symptom", None)
    session.setdefault("last_mentioned_remedy", None)
    session.setdefault("last_mentioned_ingredient", None)
    session.setdefault("last_mentioned_food", None)
    session.setdefault("last_mentioned_focus", None)
    _sync_last_mentioned_entities(session)


def _sync_last_mentioned_entities(session: dict) -> None:
    entities = session.get("last_mentioned_entities") or {}
    if not isinstance(entities, dict):
        entities = {}
    for entity_key, session_key in _MENTION_KEY_MAP.items():
        value = _clean_text(session.get(session_key))
        if value:
            entities[entity_key] = value
    session["last_mentioned_entities"] = entities


def _build_followup_suggestions(session: dict) -> list[str]:
    _sync_last_mentioned_entities(session)
    suggestions: list[str] = []

    condition_name = _clean_text((session.get("health_issue") or {}).get("name"))
    last_product = _clean_text(session.get("last_mentioned_product"))
    last_symptom = _clean_text(session.get("last_mentioned_symptom"))
    last_remedy = _clean_text(session.get("last_mentioned_remedy"))
    last_food = _clean_text(session.get("last_mentioned_food"))

    if last_product:
        suggestions.append(f"What are the ingredients in {last_product}?")
        suggestions.append(f"What are the warnings for {last_product}?")
    if last_remedy and ENABLE_REMEDY_FOLLOWUP:
        suggestions.append(f"How do I use {last_remedy}?")
    if last_symptom:
        suggestions.append(f"Why is {last_symptom} related to my condition?")
    if last_food:
        suggestions.append(f"Why is {last_food} recommended for me?")
    if condition_name:
        suggestions.append(f"Tell me more about {condition_name}.")
    suggestions.append("What foods should I include?")
    suggestions.append("What symptoms should I watch for?")

    deduped: list[str] = []
    for suggestion in suggestions:
        cleaned = _clean_text(suggestion)
        if cleaned and cleaned not in deduped:
            deduped.append(cleaned)
    return deduped[:4]


def _clarifying_followup_prompt(session: dict) -> str:
    suggestions = _build_followup_suggestions(session)
    if not suggestions:
        return "Please ask with the item name and what you want to know about it."
    return "\n".join(["Please ask with the item name and the detail you need.", *[f"- {item}" for item in suggestions[:3]]])


def _repeat_count_for_question(session: dict, normalized_key: str) -> int:
    repeat_map = session.get("followup_repeat_map") or {}
    return int(repeat_map.get(normalized_key) or 0) if normalized_key else 0


def _record_followup_question(
    session: dict,
    user_message: str,
    normalized_key: str,
    intent: str,
    action: str,
    route: str | None = None,
) -> None:
    history = session.get("followup_question_log") or []
    if not isinstance(history, list):
        history = []
    item = {"user_message": user_message, "intent": intent, "action": action}
    if route:
        item["route"] = route
    history.append(item)
    session["followup_question_log"] = history[-FOLLOWUP_HISTORY_LIMIT:]

    repeat_map = session.get("followup_repeat_map") or {}
    if normalized_key:
        repeat_map[normalized_key] = int(repeat_map.get(normalized_key) or 0) + 1
    if len(repeat_map) > FOLLOWUP_REPEAT_KEYS_LIMIT:
        repeat_map = dict(list(repeat_map.items())[-FOLLOWUP_REPEAT_KEYS_LIMIT:])
    session["followup_repeat_map"] = repeat_map


def _prepend_repeat_context(response_text: str, repeat_count: int) -> str:
    if repeat_count <= 0 or not response_text:
        return response_text
    return f"I'll answer it more directly this time.\n\n{response_text}"


def _soft_close_message(session: dict, max_depth: int) -> str:
    condition_name = _clean_text((session.get("health_issue") or {}).get("name")) or "this assessment"
    return (
        f"We have reached the follow-up limit for {condition_name}. "
        f"Please book a consultation if you need more personalized guidance beyond these {max_depth} follow-up turns."
    )


def _answer_with_rag(session: dict, user_message: str) -> FollowUpResult:
    rag_answer = answer_basic_question(user_message, session.get("turns") or [])
    response = _clean_text(rag_answer.answer)
    if not response:
        response = _clarifying_followup_prompt(session)
    citations = [citation.to_dict() for citation in rag_answer.citations]
    session["followup_last_intent"] = "rag_followup"
    session["followup_last_route"] = "rag_basic_qa"
    session["followup_last_citations"] = citations
    session["state"] = "follow_up"
    return FollowUpResult(action="reply", bot_response=response, citations=citations)


def handle_follow_up_question(session: dict, user_message: str, symptom_service=None) -> FollowUpResult:
    """
    Public entry point with policy guardrails.
    """
    del symptom_service
    msg = _clean_text(user_message)
    _ensure_followup_state(session)

    policy = get_followup_policy()
    max_depth = max(1, int(policy.get("max_depth", FOLLOWUP_MAX_DEPTH)))
    soft_word_limit = max(120, min(int(policy.get("target_word_limit", FOLLOWUP_WORD_SOFT_LIMIT)), 350))
    hard_word_limit = max(soft_word_limit, min(int(policy.get("hard_word_limit", FOLLOWUP_WORD_HARD_LIMIT)), 350))
    enable_repeat_escalation = bool(policy.get("enable_repeat_escalation", True))
    enable_suggestions = bool(policy.get("enable_suggestions", True))
    session["_followup_max_depth"] = max_depth

    if _is_reset_request(msg):
        session["followup_turn_count"] = 0
        session["followup_closed"] = False
        session["followup_last_intent"] = None
        session["followup_last_route"] = None
        session["followup_question_log"] = []
        session["followup_repeat_map"] = {}
        return FollowUpResult(
            action="reset",
            bot_response="Okay, I've reset this chat. Tell me what symptoms you're experiencing.",
        )

    if bool(session.get("followup_closed")):
        return FollowUpResult(action="reply", bot_response=_soft_close_message(session, max_depth=max_depth))

    turn_count = int(session.get("followup_turn_count") or 0)
    if turn_count >= max_depth:
        session["followup_closed"] = True
        return FollowUpResult(action="reply", bot_response=_soft_close_message(session, max_depth=max_depth))

    normalized_key = _normalize_repeat_key(msg)
    repeat_count = _repeat_count_for_question(session, normalized_key)

    try:
        result = _answer_with_rag(session, msg)
    except Exception as exc:
        logger.exception("RAG follow-up failed: %s", exc)
        result = FollowUpResult(action="reply", bot_response=_clarifying_followup_prompt(session), citations=[])

    intent = _clean_text(session.get("followup_last_intent")) or "rag_followup"
    route = _clean_text(session.get("followup_last_route")) or None
    _record_followup_question(
        session=session,
        user_message=msg,
        normalized_key=normalized_key,
        intent=intent,
        action=result.action,
        route=route,
    )

    if result.action != "reply":
        return result

    response_text = _clean_text(result.bot_response)
    if enable_repeat_escalation:
        response_text = _prepend_repeat_context(response_text, repeat_count)
    if _word_count(response_text) > soft_word_limit:
        response_text = _trim_words(response_text, soft_word_limit)
    if _word_count(response_text) > hard_word_limit:
        response_text = _trim_words(response_text, hard_word_limit)

    followup_suggestions = _build_followup_suggestions(session) if enable_suggestions else []

    turn_count += 1
    session["followup_turn_count"] = turn_count
    if turn_count >= max_depth:
        session["followup_closed"] = True
        followup_suggestions = []
        close_line = (
            "\n\nWe are done with follow-up for this session. "
            "Please book a consultation for more personalized guidance."
        )
        response_text = _trim_words(f"{response_text}{close_line}", hard_word_limit)

    result.bot_response = response_text
    result.followup_suggestions = followup_suggestions
    result.citations = result.citations or session.get("followup_last_citations") or []
    session["state"] = "follow_up"
    return result


async def handle_follow_up_question_async(session: dict, user_message: str, symptom_service=None) -> FollowUpResult:
    """Run follow-up handling away from the async request event loop."""
    return await run_blocking_io(
        handle_follow_up_question,
        session,
        user_message,
        symptom_service=symptom_service,
    )
