"""
Flow dispatcher for the unified case_1 chat stack.
"""

from __future__ import annotations

import logging
from typing import Literal

from ...orchestrator import get_orchestrator
from ...schemas.chat import ChatApiResponse, ChatNormalResponse
from .health_issue_service import get_health_issue_service
from .text_normalizer import normalize_chat_text

from .case_1_handler.health_issue_flow import handle_case1 as handle_health_issue_case1
from .case_1_handler.symptom_flow import handle_symptom_case1
from .case_1_handler.derived_health_issue_flow import (
    handle_case1_derived_from_symptom as handle_derived_health_issue_case1,
)

logger = logging.getLogger(__name__)

Case1Track = Literal["health_issue", "derived_health_issue", "symptom"]

ALLOW_ON_THE_FLY_DERIVED_HI = False
REQUIRE_SYMPTOM_FLAG_FOR_DERIVED = True
SYMPTOM_FLAG_KEYS = ("allow_derived_health_issue", "derive_to_health_issue", "build_derived_hi")


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _dataset(name: str) -> list[dict]:
    ds = get_orchestrator().get_dataset(name) or []
    return ds if isinstance(ds, list) else []


def _truthy(value: object) -> bool:
    if isinstance(value, bool):
        return value
    s = _clean_text(value).lower()
    return s in {"1", "true", "yes", "y", "on"}


def _normalize_chat_response(response: ChatApiResponse, chat_turns: list) -> ChatApiResponse:
    """Normalize assistant output before it reaches the API layer."""
    if isinstance(response, ChatNormalResponse):
        response.message = normalize_chat_text(response.message or "")
        if response.followup_suggestions:
            normalized_suggestions = []
            for item in response.followup_suggestions:
                normalized = normalize_chat_text(item)
                if normalized:
                    normalized_suggestions.append(normalized)
            response.followup_suggestions = normalized_suggestions or None

    if chat_turns:
        last_turn = chat_turns[-1]
        if getattr(last_turn, "role", None) == "assistant":
            last_turn.content = normalize_chat_text(getattr(last_turn, "content", ""))

    return response


def _clear_case_tracks(session: dict) -> None:
    """
    Reset flow-specific runtime state before starting a new track.
    """
    for k in (
        "health_issue",
        "health_issue_id",
        "health_issue_questions",
        "current_health_issue_question_index",
        "matched_symptoms",
        "symptoms_to_check",
        "confirmed_symptoms",
        "current_symptom_index",
        "current_question_index",
        "generated_question_symptom_index",
        "answers",
        "asked_questions",
        "adaptive_mode",
        "question_product_decisions",
        "foods_to_include",
        "foods_to_avoid",
        "question_decision_trace",
        "health_issue_copy_from_symptom",
        "health_issue_is_derived_from_symptom",
        "derived_health_issue",
        "derived_from_symptom_id",
        "derived_from_user_message",
        "symptom",
        "symptom_id",
        "selected_options",
        "excluded_options",
        "option_queue",
        "current_option_index",
        "current_option_followup_index",
        "current_option_qualifier_index",
        "case_1_track",
        "product",
        "product_id",
        "remedy",
        "remedy_id",
        "food",
        "food_id",
        "followup_context",
        "followup_turn_count",
        "followup_question_log",
        "followup_repeat_map",
        "followup_last_intent",
        "followup_last_route",
        "followup_closed",
        "last_opened_item",
        "last_mentioned_entities",
        "last_mentioned_product",
        "last_mentioned_symptom",
        "last_mentioned_remedy",
        "last_mentioned_ingredient",
        "last_mentioned_food",
        "last_mentioned_focus",
    ):
        session.pop(k, None)


# -----------------------------------------------------------------------------
# HEALTH ISSUE RESOLUTION
# -----------------------------------------------------------------------------
def _get_health_issue_by_id(health_issue_id: str) -> dict | None:
    hid = _clean_text(health_issue_id)
    if not hid:
        return None

    svc = get_health_issue_service()
    getter = getattr(svc, "get_by_id", None)
    if callable(getter):
        try:
            return getter(hid)
        except Exception:
            logger.exception("health_issue_service.get_by_id failed; falling back to dataset lookup")

    for hi in _dataset("health_issues"):
        if _clean_text(hi.get("id")) == hid:
            return hi
    return None


def _resolve_health_issue_from_message(user_message: str) -> dict | None:
    svc = get_health_issue_service()
    try:
        return svc.search(user_message)
    except Exception:
        logger.exception("health_issue_service.search failed")
        return None


# -----------------------------------------------------------------------------
# SYMPTOM RESOLUTION
# -----------------------------------------------------------------------------
def _resolve_symptom_from_message(user_message: str) -> dict | None:
    msg = (user_message or "").strip()
    if not msg:
        return None

    symptoms = _dataset("symptoms")
    if not symptoms:
        return None

    from .followup import find_entity_mentions

    matched = find_entity_mentions(
        msg,
        symptoms,
        name_keys=("name",),
        alias_keys=("synonyms", "patient_phrases"),
    )
    return matched[0] if matched else None


def _resolve_mapped_health_issue_from_symptom(symptom: dict) -> dict | None:
    if not isinstance(symptom, dict):
        return None

    symptom_id = _clean_text(symptom.get("id"))
    if not symptom_id:
        return None

    hid = _clean_text(symptom.get("derived_health_issue_id"))
    if hid:
        return _get_health_issue_by_id(hid)

    if bool(symptom.get("is_health_issue")):
        hid2 = _clean_text(symptom.get("health_issue_id"))
        if hid2:
            return _get_health_issue_by_id(hid2)

    for map_name in ("symptom_health_issue_map", "health_issue_symptom_map"):
        for row in _dataset(map_name):
            if not isinstance(row, dict):
                continue
            if _clean_text(row.get("symptom_id")) != symptom_id:
                continue
            mapped_hi_id = _clean_text(row.get("health_issue_id"))
            if mapped_hi_id:
                return _get_health_issue_by_id(mapped_hi_id)

    return None


def _symptom_allows_on_the_fly_derived(symptom: dict) -> bool:
    if not isinstance(symptom, dict):
        return False
    if not ALLOW_ON_THE_FLY_DERIVED_HI:
        return False
    if not REQUIRE_SYMPTOM_FLAG_FOR_DERIVED:
        return True

    for key in SYMPTOM_FLAG_KEYS:
        if key in symptom and _truthy(symptom.get(key)):
            return True
    return False


def _build_derived_health_issue_from_symptom(symptom: dict, user_message: str) -> dict:
    symptom_id = _clean_text(symptom.get("id")) or "unknown_symptom"
    symptom_name = _clean_text(symptom.get("name")) or "Unknown Symptom"

    return {
        "id": f"derived_hi_from_symptom:{symptom_id}",
        "name": symptom_name,
        "overview": f"Derived from symptom mention: {symptom_name}",
        "copy_from_symptom": True,
        "is_runtime_derived": True,
        "derived_from": {
            "type": "symptom",
            "symptom_id": symptom_id,
            "symptom_name": symptom_name,
            "user_message": (user_message or "").strip(),
        },
        "red_flag_ids": [],
    }


def _prime_health_issue_flow(session: dict, health_issue: dict) -> None:
    health_issue_service = get_health_issue_service()

    _clear_case_tracks(session)
    session["case"] = 1
    session["case_1_track"] = "health_issue"
    session["state"] = "initial"
    session["health_issue"] = health_issue
    session["health_issue_id"] = health_issue.get("id")

    try:
        symptoms = health_issue_service.get_symptoms(health_issue["id"])
    except Exception:
        logger.exception("health_issue_service.get_symptoms failed; using empty symptom list")
        symptoms = []

    session["symptoms_to_check"] = symptoms or []
    session["current_symptom_index"] = 0
    session.setdefault("confirmed_symptoms", [])
    session.setdefault("answers", {})


def _prime_derived_health_issue_flow(session: dict, health_issue: dict, symptom: dict | None = None, user_message: str = "") -> None:
    _clear_case_tracks(session)
    session["case"] = 1
    session["case_1_track"] = "derived_health_issue"
    session["state"] = "initial"

    session["derived_health_issue"] = health_issue
    session["health_issue"] = health_issue
    session["health_issue_id"] = health_issue.get("id")

    session["health_issue_copy_from_symptom"] = True
    session["health_issue_is_derived_from_symptom"] = True

    if symptom and isinstance(symptom, dict):
        session["derived_from_symptom_id"] = _clean_text(symptom.get("id")) or None
        session["symptom"] = symptom
        session["symptom_id"] = symptom.get("id")
        session["derived_from_user_message"] = (user_message or "").strip()

    session.setdefault("confirmed_symptoms", [])
    session.setdefault("symptoms_to_check", [])
    session.setdefault("current_symptom_index", 0)
    session.setdefault("answers", {})


def _prime_symptom_flow(session: dict, symptom: dict, user_message: str) -> None:
    _clear_case_tracks(session)
    session["case"] = 1
    session["case_1_track"] = "symptom"
    session["state"] = "initial"

    symptom_with_context = dict(symptom)
    symptom_with_context["user_context"] = (user_message or "").strip()
    session["symptom"] = symptom_with_context
    session["symptom_id"] = symptom_with_context.get("id")
    session.setdefault("answers", {})


# -----------------------------------------------------------------------------
# TRACK CONTINUATION
# -----------------------------------------------------------------------------
async def _continue_existing_track(
    session: dict,
    user_message: str,
    turn_number: int,
    chat_turns: list,
    session_id: str,
) -> ChatApiResponse | None:
    case = session.get("case")

    # Case 1 continuation
    if case == 1:
        track = session.get("case_1_track")
        if track == "health_issue":
            return await handle_health_issue_case1(session, user_message, turn_number, chat_turns, session_id=session_id)
        if track == "derived_health_issue":
            return await handle_derived_health_issue_case1(session, user_message, turn_number, chat_turns, session_id=session_id)
        if track == "symptom":
            return await handle_symptom_case1(session, user_message, turn_number, chat_turns, session_id=session_id)

    return None


# -----------------------------------------------------------------------------
# MAIN DISPATCH
# -----------------------------------------------------------------------------
async def dispatch_chat(
    session: dict,
    user_message: str,
    turn_number: int,
    chat_turns: list,
    session_id: str = "",
) -> ChatApiResponse:
    logger.info(
        "DISPATCH: case=%s c1_track=%s state=%s msg=%r",
        session.get("case"),
        session.get("case_1_track"),
        session.get("state"),
        user_message,
    )

    # 0) Continue existing flow if already started
    existing = await _continue_existing_track(session, user_message, turn_number, chat_turns, session_id)
    if existing is not None:
        return _normalize_chat_response(existing, chat_turns)

    # 1) Existing: Try Health Issue search
    health_issue = _resolve_health_issue_from_message(user_message)
    if health_issue:
        logger.info(
            "DISPATCH: routed -> health_issue_flow (matched health issue id=%s)",
            _clean_text(health_issue.get("id")),
        )
        _prime_health_issue_flow(session, health_issue)
        response = await handle_health_issue_case1(session, user_message, turn_number, chat_turns, session_id=session_id)
        return _normalize_chat_response(response, chat_turns)

    # 2) Existing: Try Symptom match
    symptom = _resolve_symptom_from_message(user_message)
    if symptom:
        sid = _clean_text(symptom.get("id"))
        logger.info("DISPATCH: symptom matched id=%s", sid)

        mapped_hi = _resolve_mapped_health_issue_from_symptom(symptom)
        if mapped_hi:
            if not bool(mapped_hi.get("copy_from_symptom")):
                mapped_hi = dict(mapped_hi)
                mapped_hi["copy_from_symptom"] = True

            logger.info(
                "DISPATCH: routed -> derived_health_issue_flow (mapped health issue id=%s)",
                _clean_text(mapped_hi.get("id")),
            )
            _prime_derived_health_issue_flow(session, mapped_hi, symptom=symptom, user_message=user_message)
            response = await handle_derived_health_issue_case1(
                session,
                user_message,
                turn_number,
                chat_turns,
                session_id=session_id,
            )
            return _normalize_chat_response(response, chat_turns)

        if _symptom_allows_on_the_fly_derived(symptom):
            derived_hi = _build_derived_health_issue_from_symptom(symptom, user_message)
            logger.info(
                "DISPATCH: routed -> derived_health_issue_flow (on-the-fly derived id=%s)",
                _clean_text(derived_hi.get("id")),
            )
            _prime_derived_health_issue_flow(session, derived_hi, symptom=symptom, user_message=user_message)
            response = await handle_derived_health_issue_case1(
                session,
                user_message,
                turn_number,
                chat_turns,
                session_id=session_id,
            )
            return _normalize_chat_response(response, chat_turns)

        logger.info("DISPATCH: routed -> symptom_flow (pure symptom track)")
        _prime_symptom_flow(session, symptom, user_message)
        response = await handle_symptom_case1(session, user_message, turn_number, chat_turns, session_id=session_id)
        return _normalize_chat_response(response, chat_turns)

    # 3) Fallback
    logger.info("DISPATCH: fallback (no guided health issue or symptom match)")
    return _normalize_chat_response(
        ChatNormalResponse(
            mode="normal",
            message=(
                "I could not find a guided health issue or symptom flow for that. "
                "You can ask a general question, or tell me clearly that you want a guided care plan."
            ),
        ),
        chat_turns,
    )
