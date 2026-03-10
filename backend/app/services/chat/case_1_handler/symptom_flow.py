# backend/app/services/chat/case2_handler/symptom_flow.py
"""
Case 2: Symptom <-> Product Flow

Goal (matches your notes):
- If the user is NOT in a Health Issue flow, and we detect a Symptom, we run Symptom <-> Product.
- In this flow we DO NOT behave like a health issue. We focus on symptom relief + product selection.
- We ask a small set of product-qualification questions (allergies, age, preferences, etc.)
- Then we show product recommendations linked to that symptom.
- After recommendations, we accept follow-up questions (product details / ingredients / remedy instructions / foods etc.)
  using your existing follow-up router/service, same way as Case 1.

Important:
- This file is designed to NOT break your existing logic.
- It tries to use your existing services if present (recommendation service, llm_service).
- Where your project does not yet have a specific function (e.g., get_products_for_symptom),
  it safely falls back to dataset lookup patterns.

You can call this handler from flow_dispatcher.py as `handle_case2(...)`.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from ....orchestrator import get_orchestrator
from ....schemas.chat import ChatApiResponse, ChatNormalResponse, ChatTurn
from ....services.llm_service import llm_service
from ..followup import find_entity_mentions
from ..post_recomendation_service import handle_follow_up_question
from ..recommendation import get_recommendation_service
from ..session_manager import get_session_manager

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _dataset(name: str) -> list[dict]:
    ds = get_orchestrator().get_dataset(name) or []
    return ds if isinstance(ds, list) else []


def _resolve_symptom_from_message(user_message: str) -> dict | None:
    """
    Resolve symptom by name/synonyms/patient_phrases from dataset 'symptoms'.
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


def _get_products_for_symptom(symptom_id: str) -> list[dict]:
    """
    Get products linked to a symptom.

    We try these methods in order:

    1) recommendation_service.get_products_for_symptom(symptom_id)
    2) dataset 'symptom_products' (common pattern): rows {symptom_id, product_id, ...}
    3) dataset 'symptom_product_relationships' (alternate name)
    4) symptom may already contain products: symptom["products"] = [{product_id, ...}, ...]

    Return value:
    - list of dicts where each dict at minimum has "id" or "product_id" and optionally name/dosage/reason.
    """
    sid = _clean_text(symptom_id)
    if not sid:
        return []

    recommendation_service = get_recommendation_service()

    getter = getattr(recommendation_service, "get_products_for_symptom", None)
    if callable(getter):
        try:
            res = getter(sid)
            if isinstance(res, list):
                return [r for r in res if isinstance(r, dict)]
        except Exception:
            logger.exception("recommendation_service.get_products_for_symptom failed; falling back to datasets")

    # Dataset mapping patterns
    product_rows: list[dict] = []
    for map_name in ("symptom_products", "symptom_product_relationships"):
        mapping = _dataset(map_name)
        if mapping:
            for row in mapping:
                if not isinstance(row, dict):
                    continue
                if _clean_text(row.get("symptom_id")) != sid:
                    continue
                product_rows.append(row)

    # If mapping rows exist, enrich with product details if possible
    if product_rows:
        products_ds = _dataset("products")
        products_by_id = {
            _clean_text(p.get("id")): p for p in products_ds if isinstance(p, dict) and _clean_text(p.get("id"))
        }

        out: list[dict] = []
        for row in product_rows:
            pid = _clean_text(row.get("product_id") or row.get("id"))
            if not pid:
                continue
            prod = products_by_id.get(pid, {})
            out.append(
                {
                    "product_id": pid,
                    "name": _clean_text(prod.get("name")) or _clean_text(row.get("product_name")) or "Unknown Product",
                    "dosage": _clean_text(row.get("dosage")) or _clean_text(prod.get("dosage")) or None,
                    "reason": _clean_text(row.get("reason")) or None,
                    "raw": row,
                }
            )
        return out

    return []


def _default_product_questions(symptom: dict) -> list[dict]:
    """
    Product-qualification questions for symptom<->product flow.
    Admin can override by storing something like symptom["product_questions"].

    Each question is a dict:
      { id, text, type, options(optional) }
    """
    # If you later add admin-configured product questions per symptom, support it here:
    configured = symptom.get("product_questions")
    if isinstance(configured, list) and configured:
        return [q for q in configured if isinstance(q, dict)]

    # Safe defaults (minimal, avoids medical diagnosis, focuses on product fit)
    return [
        {
            "id": "age_group",
            "text": "Is this for an adult or a child?",
            "type": "single_choice",
            "options": ["Adult", "Child"],
        },
        {
            "id": "allergies",
            "text": "Do you have any allergies or ingredients you must avoid? If none, say 'no'.",
            "type": "free_text",
        },
        {
            "id": "pregnancy",
            "text": "Are you pregnant or breastfeeding? If not applicable, say 'no'.",
            "type": "yes_no",
        },
        {
            "id": "preference",
            "text": "Do you prefer capsules, tablets, liquid, or no preference?",
            "type": "single_choice",
            "options": ["Capsules", "Tablets", "Liquid", "No preference"],
        },
    ]


def _format_question(symptom: dict, question: dict) -> str:
    """
    Keep admin question text as-is. Similar style to Case 1 format_question_llm.
    """
    qtext = _clean_text(question.get("text"))
    qtype = _clean_text(question.get("type")) or "free_text"
    options = question.get("options") or []
    if not qtext:
        # Defensive fallback
        symptom_name = _clean_text(symptom.get("name")) or "this symptom"
        return llm_service.rephrase_followup_question(
            symptom_name=symptom_name,
            question_text=f"Can you tell me more so I can recommend products for {symptom_name}?",
            question_type=qtype,
            options=options if isinstance(options, list) else [],
        )

    lines = [qtext]
    if qtype in {"single_choice", "multi_choice"} and isinstance(options, list) and options:
        lines.append("Options:")
        for opt in options:
            opt_t = _clean_text(opt)
            if opt_t:
                lines.append(f"- {opt_t}")
    return "\n".join(lines).strip()


def _format_symptom_product_recommendations(session: dict) -> str:
    """
    Short handoff text like Case 1. UI can show popup recommendations.
    """
    symptom = session.get("symptom", {}) or {}
    symptom_name = _clean_text(symptom.get("name")) or "your symptom"
    return (
        "Please wait while I suggest suitable options.\n\n"
        f"Preparing recommendations for **{symptom_name}**…"
    )


# ---------------------------------------------------------------------
# Main handler
# ---------------------------------------------------------------------
async def handle_case2(
    session: dict,
    user_message: str,
    turn_number: int,
    chat_turns: list,
    session_id: str = "",
) -> ChatApiResponse:
    """
    Handle Case 2: Symptom <-> Product flow.
    """
    session_manager = get_session_manager()
    session.setdefault("answers", {})

    state = session.get("state", "initial")
    bot_response = ""
    followup_suggestions: list[str] | None = None

    logger.info(f"Case 2 state: {state}")

    # -----------------------------------------------------------------
    # STATE: initial
    # - Resolve symptom and load linked products
    # - Begin product-qualification questions
    # -----------------------------------------------------------------
    if state == "initial":
        symptom = session.get("symptom")
        if not isinstance(symptom, dict) or not _clean_text(symptom.get("id")):
            symptom = _resolve_symptom_from_message(user_message)

        if not symptom:
            bot_response = (
                "I couldn't find that symptom in my database. Could you rephrase it?\n\n"
                'Examples: "headache", "nausea", "cough", "sore throat"'
            )
        else:
            session["case"] = 2
            session["symptom"] = symptom
            session["symptom_id"] = symptom.get("id")

            products = _get_products_for_symptom(_clean_text(symptom.get("id")))
            session["linked_products"] = products

            # Start asking product questions
            questions = _default_product_questions(symptom)
            session["product_questions"] = questions
            session["current_product_question_index"] = 0
            session["state"] = "asking_product_questions"

            if questions:
                bot_response = _format_question(symptom, questions[0])
            else:
                # If no questions configured, go directly to recommendations
                session["state"] = "recommendations"
                bot_response = _format_symptom_product_recommendations(session)

    # -----------------------------------------------------------------
    # STATE: asking_product_questions
    # - Ask sequential questions and store answers
    # - After last question -> recommendations
    # -----------------------------------------------------------------
    elif state == "asking_product_questions":
        symptom = session.get("symptom", {}) or {}
        questions = session.get("product_questions", []) or []
        qidx = int(session.get("current_product_question_index", 0) or 0)

        if qidx >= len(questions):
            session["state"] = "recommendations"
            bot_response = _format_symptom_product_recommendations(session)
        else:
            question = questions[qidx]
            qid = _clean_text(question.get("id")) or f"pq{qidx}"
            qtype = _clean_text(question.get("type")) or "free_text"
            options = question.get("options") or []
            options = options if isinstance(options, list) else []

            parsed = llm_service.parse_answer(user_message, qtype, options)

            if parsed.get("needs_clarification"):
                bot_response = _format_question(symptom, question)
            else:
                # Store under a separate keyspace so it doesn't collide with Case 1 symptom answers
                session.setdefault("product_flow_answers", {})
                session["product_flow_answers"][qid] = parsed

                qidx += 1
                session["current_product_question_index"] = qidx

                if qidx < len(questions):
                    bot_response = _format_question(symptom, questions[qidx])
                else:
                    session["state"] = "recommendations"
                    bot_response = _format_symptom_product_recommendations(session)

    # -----------------------------------------------------------------
    # STATE: recommendations
    # - UI shows recommendations; we only show a short message
    # - After that, follow-up questions handled by existing follow-up service
    # -----------------------------------------------------------------
    elif state == "recommendations":
        # First time entering recommendations, send the handoff message
        # On subsequent user messages, treat as follow-up Q&A
        if not session.get("recommendations_shown"):
            session["recommendations_shown"] = True
            bot_response = _format_symptom_product_recommendations(session)
        else:
            # Reuse your existing follow-up Q&A logic.
            # It already supports: product details, ingredients, remedy instructions, foods include/avoid, etc.
            result = handle_follow_up_question(session, user_message)
            followup_suggestions = result.followup_suggestions or None

            if result.action == "reset":
                case = session.get("case")
                session.clear()
                session.update(session_manager.init_session())
                session["case"] = case
                bot_response = result.bot_response or "Session reset. Please tell me your symptom."

            elif result.action == "restart_flow":
                bot_response = (
                    "Recommendations were already provided. If you need clarification, ask a follow-up question.\n\n"
                    "Examples:\n"
                    "• What is this product?\n"
                    "• What are the warnings?\n"
                    "• List ingredients\n"
                    "• How do I use this remedy?\n\n"
                    "To begin a new consultation, type restart."
                )
                if user_message.lower().strip() in ["restart", "start over", "new", "reset"]:
                    case = session.get("case")
                    session.clear()
                    session.update(session_manager.init_session())
                    session["case"] = case
                    bot_response = "Session reset. Please tell me your symptom."
                    followup_suggestions = None

            else:
                bot_response = result.bot_response or ""

    # -----------------------------------------------------------------
    # Unknown state fallback
    # -----------------------------------------------------------------
    else:
        session["state"] = "initial"
        bot_response = "Let's start over. Please tell me your symptom."

    # -----------------------------------------------------------------
    # Record assistant turn (same pattern as Case 1)
    # -----------------------------------------------------------------
    assistant_turn = ChatTurn(
        count=turn_number,
        role="assistant",
        content=bot_response,
        timestamp=datetime.now(timezone.utc),
    )
    chat_turns.append(assistant_turn)

    if session_id:
        try:
            session_manager.save_message(session_id, "assistant", bot_response)
        except Exception:
            logger.exception("Failed saving assistant message for Case 2")

    logger.info(f"Case 2 response state: {session.get('state')}")
    return ChatNormalResponse(mode="normal", message=bot_response, followup_suggestions=followup_suggestions)
