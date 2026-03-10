"""
Flow Dispatcher (Pre-Router)

Goal:
- Decide which conversation flow to run BEFORE entering handlers.
- Keep Case 1 health_issue_flow intact.

Routing rules (your logic):
1) Try Health Issue search first.
2) If not found -> try Symptom match.
3) If symptom can be treated as a derived/copied Health Issue -> run Case 1 (Health Issue).
4) Else -> fallback message (we are NOT doing symptom<->product yet).

Notes:
- This file does NOT change Case 1 logic. It only chooses the flow.
- For derived-from-symptom security, we either:
  A) resolve an existing Health Issue linked to that symptom (copy_from_symptom in schema), OR
  B) build a minimal derived Health Issue object on the fly and tag copy_from_symptom=True.
"""

from __future__ import annotations

import logging

from ...orchestrator import get_orchestrator
from ...schemas.chat import ChatApiResponse, ChatNormalResponse
from .followup import find_entity_mentions
from .health_issue_service import get_health_issue_service
from .session_manager import get_session_manager

# Case 1 handler (moved file)
from .case_1_handler.health_issue_flow import handle_case1

logger = logging.getLogger(__name__)


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _dataset(name: str) -> list[dict]:
    ds = get_orchestrator().get_dataset(name) or []
    return ds if isinstance(ds, list) else []


def _get_health_issue_by_id(health_issue_id: str) -> dict | None:
    """
    Fetch a health issue by id.
    - If your health_issue_service has get_by_id(), we use it.
    - Otherwise fallback to orchestrator dataset "health_issues".
    """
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
    """Rule 1: Health Issue search first."""
    svc = get_health_issue_service()
    try:
        return svc.search(user_message)
    except Exception:
        logger.exception("health_issue_service.search failed")
        return None


def _resolve_symptom_from_message(user_message: str) -> dict | None:
    """
    Rule 2: If no health issue, match symptom by name/synonyms/patient_phrases.
    Uses your existing find_entity_mentions helper.
    """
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

    if not matched:
        return None

    best = matched[0]
    return best if isinstance(best, dict) else None


def _resolve_derived_health_issue_from_symptom(symptom: dict) -> dict | None:
    """
    Rule 3: If a symptom is copied/derived into a health issue, treat it as a health issue.

    Supported patterns (non-breaking):
    A) symptom["derived_health_issue_id"] -> health_issue_id
    B) symptom["is_health_issue"]=True and symptom["health_issue_id"]
    C) mapping dataset: symptom_health_issue_map or health_issue_symptom_map
       rows: { "symptom_id": "...", "health_issue_id": "..." }
    """
    if not isinstance(symptom, dict):
        return None

    symptom_id = _clean_text(symptom.get("id"))
    if not symptom_id:
        return None

    # Pattern A
    hid = _clean_text(symptom.get("derived_health_issue_id"))
    if hid:
        return _get_health_issue_by_id(hid)

    # Pattern B
    if bool(symptom.get("is_health_issue")):
        hid2 = _clean_text(symptom.get("health_issue_id"))
        if hid2:
            return _get_health_issue_by_id(hid2)

    # Pattern C (mapping datasets)
    for map_name in ("symptom_health_issue_map", "health_issue_symptom_map"):
        mapping = _dataset(map_name)
        for row in mapping:
            if not isinstance(row, dict):
                continue
            if _clean_text(row.get("symptom_id")) != symptom_id:
                continue
            mapped_hi_id = _clean_text(row.get("health_issue_id"))
            if mapped_hi_id:
                return _get_health_issue_by_id(mapped_hi_id)

    return None


def _build_derived_health_issue_from_symptom(symptom: dict, user_message: str) -> dict:
    """
    If no explicit linked Health Issue exists, we create a derived Health Issue object.
    This ensures that after recommendations, follow-up remains Health Issue (not symptom).
    """
    symptom_id = _clean_text(symptom.get("id")) or "unknown_symptom"
    symptom_name = _clean_text(symptom.get("name")) or "Unknown Symptom"

    return {
        "id": f"derived_hi_from_symptom:{symptom_id}",
        "name": symptom_name,
        "overview": f"Derived from symptom mention: {symptom_name}",
        # your schema tag
        "copy_from_symptom": True,
        # optional trace/provenance
        "derived_from": {
            "type": "symptom",
            "symptom_id": symptom_id,
            "symptom_name": symptom_name,
            "user_message": (user_message or "").strip(),
        },
        "red_flag_ids": [],
    }


def _prime_case1_session(session: dict, health_issue: dict) -> None:
    """
    Prepare the session so Case 1 can start normally without changing Case 1 code.
    """
    health_issue_service = get_health_issue_service()

    session["case"] = 1
    session["state"] = "initial"
    session.setdefault("answers", {})

    session["health_issue"] = health_issue
    session["health_issue_id"] = health_issue.get("id")

    # Security flags: keep post-recommendation follow-up in HI context
    if bool(health_issue.get("copy_from_symptom")):
        session["health_issue_copy_from_symptom"] = True
        session["health_issue_is_derived_from_symptom"] = True

    try:
        symptoms = health_issue_service.get_symptoms(health_issue["id"])
    except Exception:
        logger.exception("health_issue_service.get_symptoms failed; using empty symptom list")
        symptoms = []

    session["symptoms_to_check"] = symptoms or []
    session["current_symptom_index"] = 0
    session.setdefault("confirmed_symptoms", [])


def _prime_case1_session_from_symptom_as_derived_hi(session: dict, symptom: dict, user_message: str) -> None:
    """
    Prime Case 1 using a derived Health Issue *built from the symptom*.
    Additionally seed symptoms_to_check with the symptom, so Case 1 questioning works.
    """
    derived_hi = _build_derived_health_issue_from_symptom(symptom, user_message)

    session["case"] = 1
    session["state"] = "initial"
    session.setdefault("answers", {})

    session["health_issue"] = derived_hi
    session["health_issue_id"] = derived_hi.get("id")

    session["health_issue_copy_from_symptom"] = True
    session["health_issue_is_derived_from_symptom"] = True
    session["derived_from_symptom_id"] = _clean_text(symptom.get("id")) or None

    # Seed symptom into Case 1 symptom list
    symptom_with_context = dict(symptom)
    symptom_with_context["user_context"] = (user_message or "").strip()

    session["symptoms_to_check"] = [symptom_with_context]
    session["current_symptom_index"] = 0
    session.setdefault("confirmed_symptoms", [])


async def dispatch_chat(
    session: dict,
    user_message: str,
    turn_number: int,
    chat_turns: list,
    session_id: str = "",
) -> ChatApiResponse:
    """
    Main entry for routing -> calls selected flow handler.

    Call this from your main chat endpoint instead of calling handle_case1 directly.
    """

    # Keep existing flow if we are mid-conversation (don’t flip).
    existing_case = session.get("case")
    existing_state = _clean_text(session.get("state"))
    if existing_case == 1 and existing_state and existing_state != "initial":
        return await handle_case1(session, user_message, turn_number, chat_turns, session_id=session_id)

    # Rule 1: Health Issue search first
    health_issue = _resolve_health_issue_from_message(user_message)
    if health_issue:
        _prime_case1_session(session, health_issue)
        return await handle_case1(session, user_message, turn_number, chat_turns, session_id=session_id)

    # Rule 2: Symptom match
    symptom = _resolve_symptom_from_message(user_message)
    if symptom:
        # Rule 3A: if symptom maps to an existing Health Issue (copied-from-symptom in DB)
        derived_hi = _resolve_derived_health_issue_from_symptom(symptom)
        if derived_hi:
            # Ensure the HI is treated as copied from symptom (extra security)
            if not bool(derived_hi.get("copy_from_symptom")):
                derived_hi = dict(derived_hi)
                derived_hi["copy_from_symptom"] = True

            _prime_case1_session(session, derived_hi)
            return await handle_case1(session, user_message, turn_number, chat_turns, session_id=session_id)

        # Rule 3B: otherwise build a derived HI from symptom (your extra security)
        _prime_case1_session_from_symptom_as_derived_hi(session, symptom, user_message)
        return await handle_case1(session, user_message, turn_number, chat_turns, session_id=session_id)

    # Fallback
    session_manager = get_session_manager()
    if session_id:
        try:
            session_manager.save_message(session_id, "assistant", "")
        except Exception:
            pass

    return ChatNormalResponse(
        mode="normal",
        message=(
            "I couldn't find a matching health issue or symptom in my database. "
            "Could you rephrase or give one example symptom/condition?"
        ),
    )