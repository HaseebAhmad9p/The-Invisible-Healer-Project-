"""
Flow dispatcher for the unified case_1 chat stack.
"""

from __future__ import annotations

import logging
import re
from typing import Literal

from ...orchestrator import get_orchestrator
from ...schemas.chat import ChatApiResponse, ChatNormalResponse
from .followup import find_entity_mentions
from .health_issue_service import get_health_issue_service
from .text_normalizer import normalize_chat_text

# Case 1 handlers
from .case_1_handler.health_issue_flow import handle_case1 as handle_health_issue_case1
from .case_1_handler.symptom_flow import handle_symptom_case1
from .case_1_handler.derived_health_issue_flow import (
    handle_case1_derived_from_symptom as handle_derived_health_issue_case1,
)

from .case_1_handler.product_flow import handle_product_flow
from .case_1_handler.remedy_flow import handle_remedy_flow
from .case_1_handler.food_flow import handle_food_flow

logger = logging.getLogger(__name__)

Case1Track = Literal["health_issue", "derived_health_issue", "symptom", "product", "remedy", "food"]

_RE_INFO_INTENT = re.compile(
    r"\b(what is|tell me about|information|details|ingredient|formulation|dose|dosage|how to use|"
    r"directions|duration|warning|side effect|contraindication|instructions|steps)\b|\?",
    re.IGNORECASE,
)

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


def _looks_like_info_query(user_message: str) -> bool:
    msg = (user_message or "").strip()
    if not msg:
        return False
    return bool(_RE_INFO_INTENT.search(msg))


def _looks_like_entity_only(user_message: str) -> bool:
    """
    Treat short non-question inputs as an entity name.
    Example: "keto diet", "spinach", "black seed".
    Used to allow routing for remedies and foods without requiring "what is" or "?".
    """
    msg = re.sub(r"\s+", " ", (user_message or "").strip())
    if not msg:
        return False
    # If it already looks like a question, we don't need this helper.
    if _looks_like_info_query(msg):
        return True
    # Very short phrases are likely entity names.
    return len(msg.split()) <= 4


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
# PRODUCT / REMEDY / FOOD RESOLUTION (case_1 info mode flows)
# -----------------------------------------------------------------------------
def _resolve_product_from_message(user_message: str) -> dict | None:
    msg = (user_message or "").strip()
    if not msg:
        return None

    products = _dataset("products")
    if not products:
        return None

    # id mention
    for p in products:
        pid = _clean_text(p.get("id"))
        if pid and pid in msg:
            return p

    matched = find_entity_mentions(
        msg,
        products,
        name_keys=("name",),
        alias_keys=("brand", "npn"),
    )
    return matched[0] if matched else None


def _alias_strings(entity: dict) -> list[str]:
    """
    Collect alias-ish strings from common fields.
    Supports list[str] and str values.
    """
    vals: list[str] = []
    for key in ("synonyms", "patient_phrases", "aliases", "keywords", "tags"):
        v = entity.get(key)
        if isinstance(v, list):
            vals.extend([_clean_text(x) for x in v if _clean_text(x)])
        elif isinstance(v, str):
            t = _clean_text(v)
            if t:
                vals.append(t)
    return [x for x in vals if x]


def _resolve_remedy_from_message(user_message: str) -> dict | None:
    """
    Supports rem_* token match, entity mention, and substring fallback.
    """
    msg = (user_message or "").strip()
    if not msg:
        return None

    remedies = _dataset("remedies")
    if not remedies:
        return None

    msg_l = msg.lower()

    # 1) ID token match: rem_xxx
    m = re.search(r"\b(rem_[a-z0-9_]+)\b", msg_l)
    if m:
        rid = m.group(1)
        for r in remedies:
            if _clean_text(r.get("id")).lower() == rid:
                return r

    # 2) direct id substring mention
    for r in remedies:
        rid = _clean_text(r.get("id"))
        if rid and rid.lower() in msg_l:
            return r

    # 3) Entity mention match (name + aliases)
    matched = find_entity_mentions(
        msg,
        remedies,
        name_keys=("name", "title", "display_name"),
        alias_keys=("synonyms", "patient_phrases", "aliases", "keywords", "tags"),
    )
    if matched:
        return matched[0]

    # 4) Substring fallback
    needle = re.sub(r"\s+", " ", msg_l).strip()
    if not needle:
        return None

    best: dict | None = None
    best_score = 0

    for r in remedies:
        name = _clean_text(r.get("name") or r.get("title") or r.get("display_name")).lower()
        aliases = [a.lower() for a in _alias_strings(r)]
        haystack = [name] + aliases

        for h in haystack:
            h_norm = re.sub(r"\s+", " ", h).strip()
            if not h_norm:
                continue

            if needle == h_norm:
                return r  # perfect match

            if needle in h_norm or h_norm in needle:
                score = min(len(needle), len(h_norm))
                if score > best_score:
                    best_score = score
                    best = r

    return best


def _resolve_food_from_message(user_message: str) -> dict | None:
    """
    NEW: Resolve a food from user message.
    Supports food_* token match, entity mention, and substring fallback.
    """
    msg = (user_message or "").strip()
    if not msg:
        return None

    foods = _dataset("foods")
    if not foods:
        return None

    msg_l = msg.lower()

    # 1) ID token match: food_xxx
    m = re.search(r"\b(food_[a-z0-9_]+)\b", msg_l)
    if m:
        fid = m.group(1)
        for f in foods:
            if _clean_text(f.get("id")).lower() == fid:
                return f

    # 2) direct id substring mention
    for f in foods:
        fid = _clean_text(f.get("id"))
        if fid and fid.lower() in msg_l:
            return f

    # 3) Entity mention match (name + aliases)
    matched = find_entity_mentions(
        msg,
        foods,
        name_keys=("name",),
        alias_keys=("aliases", "tags", "keywords"),
    )
    if matched:
        return matched[0]

    # 4) Substring fallback
    needle = re.sub(r"\s+", " ", msg_l).strip()
    if not needle:
        return None

    best: dict | None = None
    best_score = 0

    for f in foods:
        name = _clean_text(f.get("name") or f.get("title") or f.get("display_name")).lower()
        aliases = [a.lower() for a in _alias_strings(f)]
        haystack = [name] + aliases

        for h in haystack:
            h_norm = re.sub(r"\s+", " ", h).strip()
            if not h_norm:
                continue

            if needle == h_norm:
                return f

            if needle in h_norm or h_norm in needle:
                score = min(len(needle), len(h_norm))
                if score > best_score:
                    best_score = score
                    best = f

    return best


def _prime_product_flow(session: dict, product: dict) -> None:
    _clear_case_tracks(session)
    session["case"] = 1
    session["case_1_track"] = "product"
    session["state"] = "initial"
    session["product_id"] = product.get("id")
    session["product"] = product
    session.setdefault("answers", {})


def _prime_remedy_flow(session: dict, remedy: dict) -> None:
    _clear_case_tracks(session)
    session["case"] = 1
    session["case_1_track"] = "remedy"
    session["state"] = "initial"
    session["remedy_id"] = remedy.get("id")
    session["remedy"] = remedy
    session.setdefault("answers", {})


def _prime_food_flow(session: dict, food: dict) -> None:
    """NEW: prime session for food flow."""
    _clear_case_tracks(session)
    session["case"] = 1
    session["case_1_track"] = "food"
    session["state"] = "initial"
    session["food_id"] = food.get("id")
    session["food"] = food
    session.setdefault("answers", {})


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
        if track == "product":
            return await handle_product_flow(session, user_message, turn_number, chat_turns, session_id=session_id)
        if track == "remedy":
            return await handle_remedy_flow(session, user_message, turn_number, chat_turns, session_id=session_id)
        if track == "food":  # <-- NEW
            return await handle_food_flow(session, user_message, turn_number, chat_turns, session_id=session_id)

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

    # 1) Product routing: entity-aware product Q/A flow
    if _looks_like_info_query(user_message):
        product = _resolve_product_from_message(user_message)
        if product:
            logger.info("DISPATCH: routed -> product_flow (product id=%s)", _clean_text(product.get("id")))
            _prime_product_flow(session, product)
            response = await handle_product_flow(session, user_message, turn_number, chat_turns, session_id=session_id)
            return _normalize_chat_response(response, chat_turns)

    # 2) Remedy routing (allow short entity‑only inputs)
    if _looks_like_info_query(user_message) or _looks_like_entity_only(user_message):
        remedy = _resolve_remedy_from_message(user_message)
        if remedy:
            logger.info("DISPATCH: routed -> remedy_flow (remedy id=%s)", _clean_text(remedy.get("id")))
            _prime_remedy_flow(session, remedy)
            response = await handle_remedy_flow(session, user_message, turn_number, chat_turns, session_id=session_id)
            return _normalize_chat_response(response, chat_turns)

    # 3) Food routing (also allow short entity-only inputs)
    if _looks_like_info_query(user_message) or _looks_like_entity_only(user_message):
        food = _resolve_food_from_message(user_message)
        if food:
            logger.info("DISPATCH: routed -> food_flow (food id=%s)", _clean_text(food.get("id")))
            _prime_food_flow(session, food)
            response = await handle_food_flow(session, user_message, turn_number, chat_turns, session_id=session_id)
            return _normalize_chat_response(response, chat_turns)

    # 4) Existing: Try Health Issue search
    health_issue = _resolve_health_issue_from_message(user_message)
    if health_issue:
        logger.info(
            "DISPATCH: routed -> health_issue_flow (matched health issue id=%s)",
            _clean_text(health_issue.get("id")),
        )
        _prime_health_issue_flow(session, health_issue)
        response = await handle_health_issue_case1(session, user_message, turn_number, chat_turns, session_id=session_id)
        return _normalize_chat_response(response, chat_turns)

    # 5) Existing: Try Symptom match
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

    # 6) Fallback
    logger.info("DISPATCH: fallback (no remedy, no health issue, no symptom match)")
    return _normalize_chat_response(
        ChatNormalResponse(
            mode="normal",
            message=(
                "I couldn't find a matching remedy, health issue, symptom, or food in my database. "
                "Could you rephrase or provide an exact name/id?"
            ),
        ),
        chat_turns,
    )
