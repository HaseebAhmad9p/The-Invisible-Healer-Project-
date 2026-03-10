"""
Derived-from-Health-Issue flow.

Purpose:
- If the user starts by describing a Symptom (not a known Health Issue),
  we "derive" a Health Issue object from that Symptom to force the rest of
  the pipeline (especially post-recommendation follow-up) to behave like Case 1 (Health Issue),
  not like Symptom flow.

Key guarantees:
- We only derive if we're confident the user message matches a symptom.
- We set health_issue["copy_from_symptom"] = True (schema tag).
- We store provenance in session to prevent later steps from reclassifying it back to symptom.
"""

import logging
from datetime import datetime, timezone

from ....orchestrator import get_orchestrator
from ....schemas.chat import ChatApiResponse, ChatNormalResponse, ChatTurn
from ....services.llm_service import llm_service
from ..followup import find_entity_mentions
from ..health_issue_service import get_health_issue_service
from ..session_manager import get_session_manager

from .health_issue_flow import handle_case1 as handle_health_issue_flow

logger = logging.getLogger(__name__)


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _pick_best_symptom_match(user_message: str) -> dict | None:
    """
    Try to identify a single best symptom match from the dataset using the same mention matcher
    you already use for red flags.

    Returns the matched symptom dict (from dataset) or None.
    """
    msg = (user_message or "").strip()
    if not msg:
        return None

    symptoms = get_orchestrator().get_dataset("symptoms") or []
    matched = find_entity_mentions(
        msg,
        symptoms,
        name_keys=("name",),
        alias_keys=("synonyms", "patient_phrases"),
    )

    # If multiple matches, we pick the first as "best" (your matcher usually returns most relevant first).
    # If you want stricter security, you can require len(matched) == 1.
    if not matched:
        return None
    return matched[0] if isinstance(matched[0], dict) else None


def _build_derived_health_issue_from_symptom(symptom: dict, user_message: str) -> dict:
    """
    Build a minimal Health Issue object derived from the symptom.

    Important: set copy_from_symptom=True so downstream knows this HI is copied from symptom.
    """
    symptom_id = _clean_text(symptom.get("id")) or "unknown_symptom"
    symptom_name = _clean_text(symptom.get("name")) or "Unknown Symptom"

    # Derived ID namespace (won't clash with real HI IDs)
    derived_id = f"derived_hi_from_symptom:{symptom_id}"

    derived = {
        "id": derived_id,
        "name": symptom_name,
        "overview": f"Derived from symptom mention: {symptom_name}",
        # Your schema tag:
        "copy_from_symptom": True,
        # Optional trace fields (safe, useful):
        "derived_from": {
            "type": "symptom",
            "symptom_id": symptom_id,
            "symptom_name": symptom_name,
            "user_message": (user_message or "").strip(),
        },
        # Keep empty by default; red flags could be added later if you decide
        "red_flag_ids": [],
    }
    return derived


def _seed_case1_session_from_derived_health_issue(session: dict, derived_hi: dict, symptom: dict, user_message: str) -> None:
    """
    Force session into Case 1 (Health Issue) shape so the rest of flow (questions, recommendations, follow-up)
    stays in Health-Issue context.

    We also seed symptoms_to_check with the matched symptom to keep the Case 1 questioning logic intact.
    """
    session["case"] = session.get("case") or "case_1"  # keep your existing convention if already set
    session["health_issue"] = derived_hi
    session["health_issue_id"] = derived_hi.get("id")

    # Security/provenance flags
    session["health_issue_is_derived_from_symptom"] = True
    session["health_issue_copy_from_symptom"] = True
    session["derived_from_symptom_id"] = _clean_text(symptom.get("id")) or None

    # Seed symptoms to check with the symptom itself (so Case 1 asks yes/no + questions if configured on symptom row)
    symptom_with_context = dict(symptom)
    symptom_with_context["user_context"] = (user_message or "").strip()

    session["symptoms_to_check"] = [symptom_with_context]
    session["current_symptom_index"] = 0
    session.setdefault("confirmed_symptoms", [])
    session.setdefault("answers", {})

    # Start in Case 1 flow
    session["state"] = "checking_symptom"


async def handle_case1_derived_from_symptom(
    session: dict,
    user_message: str,
    turn_number: int,
    chat_turns: list,
    session_id: str = "",
) -> ChatApiResponse:
    """
    Entry point for "Derived from symptom => force Health Issue (Case 1)".

    Behavior:
    - If we're already in a Case 1-ish state (health_issue exists), delegate directly.
    - If initial and health_issue not set:
        - try normal HI search; if found -> delegate
        - else detect symptom; if found -> derive HI, seed session, delegate
        - else -> ask user to rephrase (same UX style as Case 1)
    """
    health_issue_service = get_health_issue_service()
    session_manager = get_session_manager()

    session.setdefault("answers", {})
    state = session.get("state", "initial")

    # If already established Health Issue (real or derived), just run normal Case 1 flow.
    if session.get("health_issue"):
        return await handle_health_issue_flow(session, user_message, turn_number, chat_turns, session_id=session_id)

    # Only attempt derivation at the true beginning.
    if state != "initial":
        return await handle_health_issue_flow(session, user_message, turn_number, chat_turns, session_id=session_id)

    # 1) Try normal Health Issue search first.
    hi = health_issue_service.search(user_message)
    if hi:
        session["health_issue"] = hi
        session["health_issue_id"] = hi.get("id")
        # Let the normal HI flow populate symptoms_to_check, etc.
        return await handle_health_issue_flow(session, user_message, turn_number, chat_turns, session_id=session_id)

    # 2) If no HI, try symptom detection and derive.
    matched_symptom = _pick_best_symptom_match(user_message)
    if matched_symptom:
        derived_hi = _build_derived_health_issue_from_symptom(matched_symptom, user_message)
        _seed_case1_session_from_derived_health_issue(session, derived_hi, matched_symptom, user_message)
        return await handle_health_issue_flow(session, user_message, turn_number, chat_turns, session_id=session_id)

    # 3) Nothing matched -> same fallback message style.
    bot_response = (
        "I couldn't find that condition in my database. Could you try describing it differently?\n\n"
        'For example: "cold", "headache", "allergies", "flu"'
    )

    assistant_turn = ChatTurn(
        count=turn_number,
        role="assistant",
        content=bot_response,
        timestamp=datetime.now(timezone.utc),
    )
    chat_turns.append(assistant_turn)

    if session_id:
        session_manager.save_message(session_id, "assistant", bot_response)

    return ChatNormalResponse(mode="normal", message=bot_response)