"""
Post-recommendation follow-up handling for the unified case_1 chat flow.

This module intentionally keeps one live LLM path:
    recommendations -> followup.pipeline.process_followup()

It also wraps the pipeline with practical production guardrails:
- follow-up depth limiting
- repeat handling
- lightweight deterministic replies for a few safety-sensitive asks
- suggestion generation for the frontend
"""

from __future__ import annotations

import logging
import os
import re
from typing import Optional

from ...core.blocking_io import run_blocking_io
from ...schemas.admin.runtime import FollowUpResult
from ...orchestrator import get_orchestrator
from ..runtime_config_service import get_followup_policy
from .followup import build_simple_entity_answer, find_entity_mentions, process_followup

logger = logging.getLogger(__name__)

USE_FOLLOWUP_PIPELINE = os.getenv("USE_LLM_ROUTER", "true").lower() == "true"
ALLOW_REGEX_FALLBACK = os.getenv("ALLOW_REGEX_FALLBACK", "false").lower() == "true"
ENABLE_REMEDY_FOLLOWUP = os.getenv("ENABLE_REMEDY_FOLLOWUP", "true").lower() == "true"
FOLLOWUP_MAX_DEPTH = max(1, int(os.getenv("FOLLOWUP_MAX_DEPTH", "40")))
FOLLOWUP_WORD_SOFT_LIMIT = max(120, min(int(os.getenv("FOLLOWUP_MAX_WORDS", "300")), 350))
FOLLOWUP_WORD_HARD_LIMIT = max(
    FOLLOWUP_WORD_SOFT_LIMIT,
    min(int(os.getenv("FOLLOWUP_MAX_WORDS_HARD", "350")), 350),
)
FOLLOWUP_HISTORY_LIMIT = max(20, int(os.getenv("FOLLOWUP_HISTORY_LIMIT", "120")))
FOLLOWUP_REPEAT_KEYS_LIMIT = max(20, int(os.getenv("FOLLOWUP_REPEAT_KEYS_LIMIT", "300")))

_RE_RESET_INTENT = re.compile(r"\b(reset|start over|restart|new chat|clear session)\b", re.IGNORECASE)
_RE_CONSULTATION_INTENT = re.compile(
    r"\b(consult|consultation|book consultation|book a doctor|see a doctor|specialist)\b",
    re.IGNORECASE,
)
_RE_DIET_MEDICATION_QUERY = re.compile(
    r"\b(control my diet|diet.*still need.*medication|need medicine|without medication|stop medication)\b",
    re.IGNORECASE,
)
_RE_PROGRESSION_QUERY = re.compile(
    r"\b(get worse|worse over time|progress|progression|deteriorate|increase over time)\b",
    re.IGNORECASE,
)
_RE_GENERIC_VAGUE = re.compile(
    r"^(ok|okay|hmm|yes|no|why|how|what|details|explain|more|continue|go on|next)\??$",
    re.IGNORECASE,
)
_RE_STOPWORDS_FOR_REPEAT = re.compile(
    r"\b(please|kindly|can you|could you|would you|tell me|about|the|a|an|my|me|for|on|to)\b",
    re.IGNORECASE,
)
_RE_SYMPTOM_LIKE = re.compile(
    r"\b(i have|i'm having|my|hurts|pain|fever|cough|vomit|nausea|diarrhea|headache|dizzy|rash|breathing)\b",
    re.IGNORECASE,
)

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
    return str(value).strip()


def _word_count(text: str) -> int:
    return len((text or "").strip().split())


def _trim_words(text: str, max_words: int) -> str:
    if max_words <= 0:
        return ""
    words = (text or "").strip().split()
    if len(words) <= max_words:
        return (text or "").strip()
    return " ".join(words[:max_words]).rstrip(" ,.;") + "..."


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]+", " ", (text or "").strip().lower())).strip()


def _normalize_repeat_key(message: str) -> str:
    normalized = _norm(message)
    normalized = _RE_STOPWORDS_FOR_REPEAT.sub(" ", normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def _ensure_followup_state(session: dict) -> None:
    session.setdefault("followup_turn_count", 0)
    session.setdefault("followup_question_log", [])
    session.setdefault("followup_repeat_map", {})
    session.setdefault("followup_last_intent", None)
    session.setdefault("followup_last_route", None)
    session.setdefault("followup_closed", False)
    session.setdefault("last_opened_item", None)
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


def _update_followup_mentions(session: dict, mentioned: dict) -> None:
    if not isinstance(mentioned, dict):
        return

    entities = dict(session.get("last_mentioned_entities") or {})
    focus = None
    for entity_key, session_key in _MENTION_KEY_MAP.items():
        value = _clean_text(mentioned.get(entity_key))
        if not value:
            continue
        session[session_key] = value
        entities[entity_key] = value
        if entity_key in {"product_name", "remedy_name", "food_name", "symptom_name"}:
            focus = entity_key.replace("_name", "")

    if focus:
        session["last_mentioned_focus"] = focus
    session["last_mentioned_entities"] = entities


def _session_entity_names(session: dict) -> list[str]:
    names: list[str] = []
    health_issue = session.get("health_issue") or {}
    if health_issue.get("name"):
        names.append(_clean_text(health_issue.get("name")))
    for symptom in session.get("confirmed_symptoms") or []:
        if isinstance(symptom, dict) and symptom.get("name"):
            names.append(_clean_text(symptom.get("name")))
    for session_key in _MENTION_KEY_MAP.values():
        value = _clean_text(session.get(session_key))
        if value:
            names.append(value)
    return [name for name in names if name]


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


def _build_clarifying_followup_prompt(session: dict) -> str:
    suggestions = _build_followup_suggestions(session)
    if not suggestions:
        return "Please ask with the item name and what you want to know about it."
    lines = ["Please ask with the item name and the detail you need."]
    lines.extend([f"- {suggestion}" for suggestion in suggestions[:3]])
    return "\n".join(lines)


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

    item = {
        "user_message": user_message,
        "intent": intent,
        "action": action,
    }
    if route:
        item["route"] = route
    history.append(item)
    session["followup_question_log"] = history[-FOLLOWUP_HISTORY_LIMIT:]

    repeat_map = session.get("followup_repeat_map") or {}
    if normalized_key:
        repeat_map[normalized_key] = int(repeat_map.get(normalized_key) or 0) + 1
    if len(repeat_map) > FOLLOWUP_REPEAT_KEYS_LIMIT:
        trimmed = list(repeat_map.items())[-FOLLOWUP_REPEAT_KEYS_LIMIT:]
        repeat_map = dict(trimmed)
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


def _looks_vague_followup(message: str, session: dict) -> bool:
    msg = _clean_text(message)
    if not msg:
        return True
    if not _RE_GENERIC_VAGUE.match(msg):
        return False
    msg_norm = _norm(msg)
    return not any(_norm(name) and _norm(name) in msg_norm for name in _session_entity_names(session))


def _looks_like_new_symptom_intake(message: str, session: dict) -> bool:
    msg = _clean_text(message)
    if not msg or not _RE_SYMPTOM_LIKE.search(msg):
        return False
    msg_norm = _norm(msg)
    return not any(_norm(name) and _norm(name) in msg_norm for name in _session_entity_names(session))


def _build_consultation_response(session: dict) -> str:
    condition_name = _clean_text((session.get("health_issue") or {}).get("name")) or "your condition"
    return (
        f"If you want personalized care for {condition_name}, please book a consultation with a licensed clinician. "
        "Use the prescription preview and doctor recommendation section in this session to continue."
    )


def _build_diet_medication_response(session: dict) -> str:
    condition_name = _clean_text((session.get("health_issue") or {}).get("name")) or "this condition"
    return (
        f"Diet changes can help manage {condition_name}, but you should not stop or avoid prescribed medication "
        "based only on chat guidance. Please follow your clinician's instructions and discuss medication changes with them."
    )


def _build_progression_response(session: dict) -> str:
    health_issue = session.get("health_issue") or {}
    condition_name = _clean_text(health_issue.get("name")) or "this condition"
    progression_text = _clean_text(
        health_issue.get("expected_timeline_text")
        or health_issue.get("timeline_text")
        or health_issue.get("recovery_timeline_text")
    )
    if progression_text:
        return f"Here is the expected course for {condition_name}:\n\n{progression_text}"
    return (
        f"{condition_name} can change over time depending on severity, triggers, and adherence to treatment. "
        "If symptoms worsen, persist, or new warning signs appear, please seek medical care."
    )


def _build_simple_entity_fallback(session: dict, user_message: str) -> str | None:
    msg = _clean_text(user_message)
    if not msg:
        return None

    orchestrator = get_orchestrator()
    datasets: list[tuple[str, list[dict]]] = [
        ("health_issues", [session.get("health_issue")] if isinstance(session.get("health_issue"), dict) else []),
        ("symptoms", [item for item in (session.get("confirmed_symptoms") or []) if isinstance(item, dict)]),
        ("products", orchestrator.get_dataset("products") or []),
        ("foods", orchestrator.get_dataset("foods") or []),
    ]
    if ENABLE_REMEDY_FOLLOWUP:
        datasets.append(("remedies", orchestrator.get_dataset("remedies") or []))

    answers: list[str] = []
    for entity_type, items in datasets:
        matches = find_entity_mentions(msg, items)
        for item in matches[:1]:
            if isinstance(item, dict):
                answers.append(build_simple_entity_answer(entity_type, item, msg))

    return "\n\n".join(answers).strip() if answers else None


def _handle_with_followup_pipeline(session: dict, user_message: str) -> Optional[FollowUpResult]:
    if not USE_FOLLOWUP_PIPELINE:
        return None

    try:
        pipeline_result = process_followup(user_message, session)
    except Exception as exc:
        logger.error("Follow-up pipeline error: %s", exc)
        return None

    action = pipeline_result.get("action")
    response = _clean_text(pipeline_result.get("response"))
    route_keys = pipeline_result.get("route_keys") or []
    intent = _clean_text(pipeline_result.get("intent")) or "unknown"

    session["followup_last_intent"] = intent
    session["followup_last_route"] = route_keys[0] if route_keys else None

    mentioned = pipeline_result.get("entities_mentioned") or {}
    _update_followup_mentions(session, mentioned)

    if action == "reset":
        return FollowUpResult(
            action="reset",
            bot_response=response or "Okay, I've reset this chat. Tell me what symptoms you're experiencing.",
        )

    if response:
        session["state"] = "follow_up"
        return FollowUpResult(action="reply", bot_response=response)
    return None


def _handle_follow_up_question_core(session: dict, user_message: str, symptom_service=None) -> FollowUpResult:
    del symptom_service
    msg = _clean_text(user_message)

    if _RE_RESET_INTENT.search(msg):
        return FollowUpResult(
            action="reset",
            bot_response="Okay, I've reset this chat. Tell me what symptoms you're experiencing.",
        )

    if _RE_CONSULTATION_INTENT.search(msg):
        return FollowUpResult(action="reply", bot_response=_build_consultation_response(session))

    if _RE_DIET_MEDICATION_QUERY.search(msg):
        return FollowUpResult(action="reply", bot_response=_build_diet_medication_response(session))

    if _RE_PROGRESSION_QUERY.search(msg):
        return FollowUpResult(action="reply", bot_response=_build_progression_response(session))

    if _looks_like_new_symptom_intake(msg, session):
        return FollowUpResult(action="restart_flow")

    pipeline_result = _handle_with_followup_pipeline(session, msg)
    if pipeline_result:
        return pipeline_result

    if ALLOW_REGEX_FALLBACK:
        fallback = _build_simple_entity_fallback(session, msg)
        if fallback:
            return FollowUpResult(action="reply", bot_response=fallback)

    return FollowUpResult(action="reply", bot_response=_build_clarifying_followup_prompt(session))


def handle_follow_up_question(session: dict, user_message: str, symptom_service=None) -> FollowUpResult:
    """
    Public entry point with policy guardrails.
    """
    msg = _clean_text(user_message)
    _ensure_followup_state(session)

    policy = get_followup_policy()
    max_depth = max(1, int(policy.get("max_depth", FOLLOWUP_MAX_DEPTH)))
    soft_word_limit = max(120, min(int(policy.get("target_word_limit", FOLLOWUP_WORD_SOFT_LIMIT)), 350))
    hard_word_limit = max(soft_word_limit, min(int(policy.get("hard_word_limit", FOLLOWUP_WORD_HARD_LIMIT)), 350))
    enable_clarifying_fallback = bool(policy.get("enable_clarifying_fallback", True))
    enable_repeat_escalation = bool(policy.get("enable_repeat_escalation", True))
    enable_suggestions = bool(policy.get("enable_suggestions", True))
    session["_followup_max_depth"] = max_depth

    if _RE_RESET_INTENT.search(msg):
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

    if enable_clarifying_fallback and _looks_vague_followup(msg, session):
        intent = "clarify"
        result = FollowUpResult(action="reply", bot_response=_build_clarifying_followup_prompt(session))
        route = "clarify_vague"
    else:
        result = _handle_follow_up_question_core(session, msg, symptom_service=symptom_service)
        intent = _clean_text(session.get("followup_last_intent")) or (
            "restart_flow" if result.action == "restart_flow" else "follow_up"
        )
        route = _clean_text(session.get("followup_last_route")) or None
    session["followup_last_intent"] = intent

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

    followup_suggestions: list[str] = []
    if enable_suggestions:
        followup_suggestions = _build_followup_suggestions(session)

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
