"""
Health Issue flow (Case 1).

This file is the old case1_handler.py moved into:
    backend/app/services/chat/case_1_hanlder/health_issue_flow.py

Handles the conversation flow when user knows their health condition (Health Issue).
"""
import logging
import re
from datetime import datetime, timezone

from ....core.blocking_io import run_blocking_io
from ....orchestrator import get_orchestrator
from ....schemas.chat import ChatApiResponse, ChatNormalResponse, ChatTurn
from ....services.llm_service import llm_service
from ..health_issue_service import get_health_issue_service
from ..followup import find_entity_mentions
from ..session_manager import get_session_manager
from ..recommendation import get_recommendation_service
from ..post_recomendation_service import handle_follow_up_question_async

logger = logging.getLogger(__name__)

_RE_EMERGENCY = re.compile(
    r"\b(shortness of breath|difficulty breathing|trouble breathing|can't breathe|cannot breathe|"
    r"chest pain|fainting|passed out|blue lips|confusion|seizure|severe headache|high fever)\b",
    re.IGNORECASE,
)
RE_QUESTION_PLACEHOLDER_NAME = re.compile(r"^question[\s-]\d$", re.IGNORECASE)


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _normalize_logic_text(value: object) -> str:
    return _clean_text(value).lower()


def _to_float(value: object) -> float | None:
    try:
        cleaned = _clean_text(value)
        if cleaned == "":
            return None
        return float(cleaned)
    except (TypeError, ValueError):
        return None


def _format_answer_label(parsed_answer: dict) -> str:
    value = parsed_answer.get("value")
    if value is True:
        return "yes"
    if value is False:
        return "no"
    if isinstance(value, list):
        labels = [_clean_text(item) for item in value if _clean_text(item)]
        return ", ".join(labels) if labels else "multiple values"
    if value not in {None, ""}:
        return _clean_text(value)
    if parsed_answer.get("choice"):
        return _clean_text(parsed_answer.get("choice"))
    return _clean_text(parsed_answer.get("raw")) or "unknown"


def _question_rule_matches(question_type: str, parsed_answer: dict, rule: dict) -> bool:
    operator = _clean_text(rule.get("operator"))
    rule_value = _clean_text(rule.get("value"))
    rule_value_to = _clean_text(rule.get("value_to"))

    if not operator:
        return False

    if question_type in {"scale_1_5", "scale_1_10", "numeric", "duration"}:
        answer_number = _to_float(parsed_answer.get("value"))
        comparison_number = _to_float(rule_value)
        comparison_number_to = _to_float(rule_value_to)
        if answer_number is None or comparison_number is None:
            return False

        if operator == "equals":
            return answer_number == comparison_number
        if operator == "greater_than":
            return answer_number > comparison_number
        if operator == "greater_than_or_equal":
            return answer_number >= comparison_number
        if operator == "less_than":
            return answer_number < comparison_number
        if operator == "less_than_or_equal":
            return answer_number <= comparison_number
        if operator == "between" and comparison_number_to is not None:
            lower_bound = min(comparison_number, comparison_number_to)
            upper_bound = max(comparison_number, comparison_number_to)
            return lower_bound <= answer_number <= upper_bound
        return False

    if question_type == "multi_choice":
        raw_choices = parsed_answer.get("choices")
        if not isinstance(raw_choices, list):
            raw_value = parsed_answer.get("value")
            raw_choices = raw_value if isinstance(raw_value, list) else []
        normalized_choices = {_normalize_logic_text(item) for item in raw_choices if _clean_text(item)}
        if operator == "contains":
            return bool(rule_value) and _normalize_logic_text(rule_value) in normalized_choices
        if operator == "equals":
            return len(normalized_choices) == 1 and _normalize_logic_text(rule_value) in normalized_choices
        return False

    if question_type == "single_choice":
        answer_text = _normalize_logic_text(parsed_answer.get("choice") or parsed_answer.get("value"))
        if operator == "equals":
            return bool(rule_value) and answer_text == _normalize_logic_text(rule_value)
        if operator == "contains":
            return bool(rule_value) and _normalize_logic_text(rule_value) in answer_text
        return False

    answer_text = _normalize_logic_text(parsed_answer.get("value") or parsed_answer.get("raw"))
    if operator == "equals":
        return bool(rule_value) and answer_text == _normalize_logic_text(rule_value)
    if operator == "contains":
        return bool(rule_value) and _normalize_logic_text(rule_value) in answer_text
    return False


def _resolve_question_decision(question: dict, parsed_answer: dict) -> dict:
    question_type = _clean_text(question.get("type")) or "free_text"
    logic_rules = question.get("answer_logic") or []
    matched_rules: list[dict] = []

    if isinstance(logic_rules, list):
        for rule in logic_rules:
            if not isinstance(rule, dict):
                continue
            if _question_rule_matches(question_type, parsed_answer, rule):
                matched_rules.append(rule)

    if matched_rules:
        merged_decision: dict = {
            "products": [],
            "matched_rules": [
                {
                    "id": _clean_text(rule.get("id")) or None,
                    "operator": _clean_text(rule.get("operator")) or None,
                    "value": _clean_text(rule.get("value")) or None,
                    "value_to": _clean_text(rule.get("value_to")) or None,
                }
                for rule in matched_rules
            ],
        }

        for rule in matched_rules:
            decision = rule.get("decision")
            if not isinstance(decision, dict):
                continue
            raw_products = decision.get("products") or []
            if isinstance(raw_products, list):
                merged_decision["products"].extend(raw_products)

        for rule in matched_rules:
            decision = rule.get("decision")
            if not isinstance(decision, dict):
                continue

            if "stop_questions" not in merged_decision and decision.get("stop_questions") is not None:
                merged_decision["stop_questions"] = bool(decision.get("stop_questions"))
                if merged_decision["stop_questions"]:
                    merged_decision["ask_next"] = False
                    continue

            if "ask_next" not in merged_decision and decision.get("ask_next") is not None:
                merged_decision["ask_next"] = decision.get("ask_next") is not False

            next_question_id = _clean_text(decision.get("next_question_id")) or None
            if "next_question_id" not in merged_decision and next_question_id:
                merged_decision["next_question_id"] = next_question_id

        return merged_decision

    value = parsed_answer.get("value")
    if value is True:
        branch = question.get("on_yes")
    elif value is False:
        branch = question.get("on_no")
    else:
        branch = None
    return branch if isinstance(branch, dict) else {}


def _find_question_index_by_id(questions: list[dict], question_id: str) -> int | None:
    for idx, item in enumerate(questions):
        if _clean_text(item.get("id")) == question_id:
            return idx
    return None


def _sanitize_branch_products(branch: dict, question_text: str, answer_value: object) -> list[dict]:
    raw_products = branch.get("products") or []
    if not isinstance(raw_products, list):
        return []

    answer_label = _format_answer_label({"value": answer_value})
    products: list[dict] = []
    for item in raw_products:
        if not isinstance(item, dict):
            continue
        product_id = _clean_text(item.get("product_id"))
        if not product_id:
            continue
        dosage = _clean_text(item.get("dosage")) or None
        reason = _clean_text(item.get("reason")) or None
        if not reason and question_text:
            reason = f"{question_text} ({answer_label})"
        products.append(
            {
                "product_id": product_id,
                "dosage": dosage,
                "reason": reason,
            }
        )
    return products


def _record_question_products(
    session: dict,
    entity: dict,
    entity_type: str,  # "health_issue" or "symptom"
    question: dict,
    parsed_answer: dict,
    branch: dict,
) -> list[dict]:
    entity_id = _clean_text(entity.get("id")) or "unknown"
    entity_name = _clean_text(entity.get("name")) or f"Unknown {entity_type}"
    question_id = _clean_text(question.get("id")) or "unknown_question"
    question_text = _clean_text(question.get("text"))
    answer_value = parsed_answer.get("value")
    answer_label = _format_answer_label(parsed_answer)

    products = _sanitize_branch_products(branch, question_text, answer_value)

    existing = session.get("question_product_decisions") or []
    if not isinstance(existing, list):
        existing = []
    kept = [
        item
        for item in existing
        if not (
            isinstance(item, dict)
            and _clean_text(item.get("entity_id")) == entity_id
            and _clean_text(item.get("entity_type")) == entity_type
            and _clean_text(item.get("question_id")) == question_id
        )
    ]

    for product in products:
        kept.append(
            {
                "entity_id": entity_id,
                "entity_name": entity_name,
                "entity_type": entity_type,
                "question_id": question_id,
                "question_text": question_text,
                "answer": answer_label,
                "product_id": product.get("product_id"),
                "dosage": product.get("dosage"),
                "reason": product.get("reason"),
            }
        )
    session["question_product_decisions"] = kept
    return products


def _record_question_decision_trace(
    session: dict,
    entity: dict,
    entity_type: str,
    question: dict,
    parsed_answer: dict,
    branch: dict,
    branch_products: list[dict],
) -> None:
    traces = session.get("question_decision_trace") or []
    if not isinstance(traces, list):
        traces = []

    answer_value = parsed_answer.get("value")
    answer_label = _format_answer_label(parsed_answer)
    traces.append(
        {
            "entity_id": _clean_text(entity.get("id")) or "unknown",
            "entity_name": _clean_text(entity.get("name")) or f"Unknown {entity_type}",
            "entity_type": entity_type,
            "question_id": _clean_text(question.get("id")) or "unknown_question",
            "question_text": _clean_text(question.get("text")),
            "answer": answer_label,
            "ask_next": branch.get("ask_next"),
            "stop_questions": bool(branch.get("stop_questions")),
            "next_question_id": _clean_text(branch.get("next_question_id")) or None,
            "products_count": len(branch_products),
            "matched_rules": branch.get("matched_rules") or [],
        }
    )
    session["question_decision_trace"] = traces


def _resolve_next_question_position(question_idx: int, questions: list[dict], branch: dict) -> tuple[bool, int]:
    """
    Return (advance_to_next_section, next_question_index).

    Decision rules:
    - next_question_id (if valid and not self-reference) => jump there.
    - stop_questions=true => stop current question section.
    - otherwise continue sequentially.
    """
    next_question_id = _clean_text(branch.get("next_question_id"))
    if next_question_id:
        target_idx = _find_question_index_by_id(questions, next_question_id)
        if target_idx is not None and target_idx != question_idx:
            return False, target_idx

    stop_questions = branch.get("stop_questions") is True
    if stop_questions:
        return True, 0

    next_idx = question_idx + 1
    if next_idx < len(questions):
        return False, next_idx
    return True, 0


def _urgency_action(urgency: str) -> str:
    if urgency == "emergency":
        return "Please go to the nearest emergency department or call emergency services now."
    if urgency == "urgent":
        return "Please seek urgent care or same-day medical evaluation."
    return "Please book a consultation with a clinician soon."


def _build_red_flag_response(red_flag: dict | None) -> str:
    if not red_flag:
        return (
            "Your message suggests a potentially serious symptom. "
            "Please seek urgent medical care or emergency services now."
        )
    urgency = red_flag.get("urgency", "urgent")
    message = red_flag.get("message") or "This may require medical attention."
    action = _urgency_action(urgency)
    return f"{message}\n\n{action}"


def _detect_red_flag_message(user_message: str, session: dict) -> str | None:
    msg = (user_message or "").strip()
    if not msg:
        return None

    health_issue = session.get("health_issue", {}) or {}
    red_flag_ids = health_issue.get("red_flag_ids", []) or []

    recommendation_service = get_recommendation_service()
    red_flags = recommendation_service.get_red_flags_by_ids(red_flag_ids) if red_flag_ids else []

    # Match linked symptoms in red flags
    if red_flags:
        symptoms = get_orchestrator().get_dataset("symptoms") or []
        matched = find_entity_mentions(
            msg,
            symptoms,
            name_keys=("name",),
            alias_keys=("synonyms", "patient_phrases"),
        )
        matched_ids = {s.get("id") for s in matched if s.get("id")}
        for rf in red_flags:
            linked = rf.get("linked_symptoms") or []
            linked_ids = {l.get("symptom_id") for l in linked if isinstance(l, dict)}
            if matched_ids & linked_ids:
                return _build_red_flag_response(rf)

    # Fallback: emergency keyword detection
    if _RE_EMERGENCY.search(msg):
        if red_flags:
            urgency_rank = {"emergency": 3, "urgent": 2, "clinician_soon": 1}
            best = max(red_flags, key=lambda rf: urgency_rank.get(rf.get("urgency", "urgent"), 0))
            return _build_red_flag_response(best)
        return _build_red_flag_response(None)

    return None


def format_question_llm(entity: dict, question: dict) -> str:
    """Format a follow-up question from configured text (minimal/no LLM rewriting)."""
    entity_name = _clean_text(entity.get("name")) or "this item"
    question_text = _clean_text(question.get("text"))
    question_type = _clean_text(question.get("type")) or "free_text"
    options = question.get("options", []) or []
    units = _clean_text(question.get("units"))

    # If admin text exists, keep it as-is to avoid LLM drift/hallucinated rephrasing.
    if question_text:
        lines = [question_text]
        if question_type in {"single_choice", "multi_choice"} and options:
            lines.append("Options:")
            lines.extend([f"- {opt}" for opt in options if _clean_text(opt)])
            if question_type == "multi_choice":
                lines.append("You can choose more than one option if needed.")
        elif question_type == "scale_1_10":
            lines.append("Please rate from 1 (lowest) to 10 (highest).")
        elif question_type == "scale_1_5":
            lines.append("Please rate from 1 (lowest) to 5 (highest).")
        elif question_type in {"numeric", "duration"} and units:
            lines.append(f"Units: {units}")
        return "\n".join(lines).strip()

    # Defensive fallback when a question row is incomplete.
    return llm_service.rephrase_followup_question(
        symptom_name=entity_name,
        question_text=f"Can you tell me more about your {entity_name}?",
        question_type=question_type,
        options=options,
    )


def _is_question_placeholder_symptom(symptom: dict) -> bool:
    """Detect synthetic 'question X' symptom rows used as decision nodes."""
    symptom_id = _clean_text(symptom.get("id")).lower()
    symptom_name = _clean_text(symptom.get("name")).lower()
    if symptom_id.startswith("sym_question_"):
        return True
    return bool(_RE_QUESTION_PLACEHOLDER_NAME.match(symptom_name))


def get_next_symptom_question_llm(session: dict) -> str:
    """Get the question for the next symptom using LLM, or move to recommendations."""
    symptoms = session.get("symptoms_to_check", [])
    symptom_idx = session.get("current_symptom_index", 0)
    health_issue = session.get("health_issue", {})

    if symptom_idx < len(symptoms):
        next_symptom = symptoms[symptom_idx]

        # For synthetic question nodes, skip the symptom-confirmation step and ask configured question directly.
        questions = next_symptom.get("questions", []) or []
        if questions and _is_question_placeholder_symptom(next_symptom):
            session["state"] = "asking_symptom_questions"
            session["current_question_index"] = 0
            return format_question_llm(next_symptom, questions[0])

        return llm_service.rephrase_symptom_check(
            symptom_name=next_symptom.get("name", "this symptom"),
            health_issue_name=health_issue.get("name", "your condition"),
            is_first_symptom=(symptom_idx == 0),
            symptom_overview=next_symptom.get("overview", ""),
        )

    session["state"] = "recommendations"
    return format_recommendations_llm(session)


def format_recommendations_llm(session: dict) -> str:
    """Return a short loading handoff before popup recommendations appear."""
    health_issue = session.get("health_issue", {})
    condition_name = health_issue.get("name", "your condition")
    return (
        "Please wait while I am going to suggest your prescription.\n\n"
        f"Preparing recommendations for *{condition_name}*…"
    )


async def handle_case1(
    session: dict,
    user_message: str,
    turn_number: int,
    chat_turns: list,
    session_id: str = "",
) -> ChatApiResponse:
    """Handle Case 1: User knows their health issue."""
    health_issue_service = get_health_issue_service()
    session_manager = get_session_manager()

    # Avoid KeyError if answers were not initialized elsewhere.
    session.setdefault("answers", {})

    state = session.get("state", "initial")
    bot_response = ""
    followup_suggestions: list[str] | None = None

    # Backward compatibility for sessions created before generated-question state removal.
    if state == "asking_generated_question":
        legacy_idx = session.get("generated_question_symptom_index", session.get("current_symptom_index", 0))
        session["current_symptom_index"] = max(session.get("current_symptom_index", 0), legacy_idx + 1)
        session["state"] = "checking_symptom"
        state = "checking_symptom"
        bot_response = get_next_symptom_question_llm(session)

    logger.info(f"Case 1 state: {state}")

    # Red-flag detection during intake/questioning
    if state in {"initial", "checking_symptom", "asking_health_issue_questions", "asking_symptom_questions"}:
        red_flag_msg = _detect_red_flag_message(user_message, session)
        if red_flag_msg:
            bot_response = red_flag_msg
            # Do not advance state when a red flag is detected
            state = session.get("state", state)

    if not bot_response and state == "initial":
        health_issue = health_issue_service.search(user_message)

        if health_issue:
            session["health_issue"] = health_issue
            session["health_issue_id"] = health_issue.get("id")

            # Check if health issue has its own questions
            health_issue_questions = health_issue.get("questions") or []
            if health_issue_questions:
                session["health_issue_questions"] = health_issue_questions
                session["current_health_issue_question_index"] = 0
                session["state"] = "asking_health_issue_questions"
                first_question = health_issue_questions[0]
                bot_response = format_question_llm(health_issue, first_question)
            else:
                # No health issue questions, proceed to symptoms
                symptoms = health_issue_service.get_symptoms(health_issue["id"])
                session["symptoms_to_check"] = symptoms
                session["current_symptom_index"] = 0
                if "confirmed_symptoms" not in session:
                    session["confirmed_symptoms"] = []

                if symptoms:
                    session["state"] = "checking_symptom"
                    bot_response = get_next_symptom_question_llm(session)
                else:
                    session["state"] = "recommendations"
                    bot_response = format_recommendations_llm(session)
        else:
            bot_response = (
                "I couldn't find that condition in my database. Could you try describing it differently?\n\n"
                'For example: "cold", "headache", "allergies", "flu"'
            )

    # New state: asking health issue questions
    elif not bot_response and state == "asking_health_issue_questions":
        health_issue = session.get("health_issue") or {}
        questions = session.get("health_issue_questions") or []
        question_idx = session.get("current_health_issue_question_index", 0)

        if question_idx < len(questions):
            question = questions[question_idx]
            question_id = question.get("id", f"hi_q{question_idx}")
            question_type = question.get("type", "free_text")
            options = question.get("options", [])

            parsed_answer = await run_blocking_io(llm_service.parse_answer, user_message, question_type, options)

            if parsed_answer.get("needs_clarification"):
                bot_response = format_question_llm(health_issue, question)
            else:
                # Record answer under health issue ID
                hi_id = _clean_text(health_issue.get("id")) or "health_issue"
                session["answers"].setdefault(hi_id, {})
                session["answers"][hi_id][question_id] = parsed_answer

                branch = _resolve_question_decision(question, parsed_answer)
                branch_products = _record_question_products(
                    session=session,
                    entity=health_issue,
                    entity_type="health_issue",
                    question=question,
                    parsed_answer=parsed_answer,
                    branch=branch,
                )
                _record_question_decision_trace(
                    session=session,
                    entity=health_issue,
                    entity_type="health_issue",
                    question=question,
                    parsed_answer=parsed_answer,
                    branch=branch,
                    branch_products=branch_products,
                )

                advance_next, next_qidx = _resolve_next_question_position(question_idx, questions, branch)

                if not advance_next and next_qidx < len(questions):
                    session["current_health_issue_question_index"] = next_qidx
                    next_question = questions[next_qidx]
                    bot_response = format_question_llm(health_issue, next_question)
                else:
                    # Done with health issue questions – proceed to symptoms or recommendations
                    symptoms = health_issue_service.get_symptoms(health_issue.get("id"))
                    session["symptoms_to_check"] = symptoms
                    session["current_symptom_index"] = 0
                    if "confirmed_symptoms" not in session:
                        session["confirmed_symptoms"] = []

                    if symptoms:
                        session["state"] = "checking_symptom"
                        bot_response = get_next_symptom_question_llm(session)
                    else:
                        session["state"] = "recommendations"
                        bot_response = format_recommendations_llm(session)
        else:
            # No more questions (should not happen)
            symptoms = health_issue_service.get_symptoms(health_issue.get("id"))
            session["symptoms_to_check"] = symptoms
            session["current_symptom_index"] = 0
            if symptoms:
                session["state"] = "checking_symptom"
                bot_response = get_next_symptom_question_llm(session)
            else:
                session["state"] = "recommendations"
                bot_response = format_recommendations_llm(session)

    elif not bot_response and state == "checking_symptom":
        symptoms = session.get("symptoms_to_check", [])
        symptom_idx = session.get("current_symptom_index", 0)

        if symptom_idx < len(symptoms):
            current_symptom = symptoms[symptom_idx]
            is_yes = llm_service.parse_yes_no_answer(user_message)

            if is_yes is None:
                bot_response = llm_service.rephrase_symptom_check(
                    symptom_name=current_symptom.get("name", "this symptom"),
                    health_issue_name=(session.get("health_issue") or {}).get("name", "your condition"),
                    is_first_symptom=False,
                    symptom_overview=current_symptom.get("overview", ""),
                )
                # Early return to re-ask the same question
            elif is_yes:
                # Store symptom with user's context (e.g., "yes, numbness in my endpoints")
                symptom_with_context = dict(current_symptom)
                symptom_with_context["user_context"] = user_message.strip()
                session["confirmed_symptoms"].append(symptom_with_context)
                symptom_id = current_symptom.get("id")
                if symptom_id and symptom_id not in session["answers"]:
                    session["answers"][symptom_id] = {"confirmed": True}

                questions = current_symptom.get("questions", []) or []
                if questions:
                    session["state"] = "asking_symptom_questions"
                    session["current_question_index"] = 0
                    first_question = questions[0]
                    bot_response = format_question_llm(current_symptom, first_question)
                else:
                    # No health-issue-linked questions: move directly to next symptom.
                    session["current_symptom_index"] = symptom_idx + 1
                    bot_response = get_next_symptom_question_llm(session)
            else:
                session["current_symptom_index"] = symptom_idx + 1
                bot_response = get_next_symptom_question_llm(session)

    elif not bot_response and state == "asking_symptom_questions":
        symptoms = session.get("symptoms_to_check", [])
        symptom_idx = session.get("current_symptom_index", 0)
        question_idx = session.get("current_question_index", 0)

        if symptom_idx < len(symptoms):
            current_symptom = symptoms[symptom_idx]
            questions = current_symptom.get("questions", []) or []

            if question_idx < len(questions):
                symptom_id = current_symptom.get("id", "unknown")
                question = questions[question_idx]
                question_id = question.get("id", f"q{question_idx}")
                question_type = question.get("type", "free_text")
                options = question.get("options", [])

                parsed_answer = await run_blocking_io(llm_service.parse_answer, user_message, question_type, options)

                if parsed_answer.get("needs_clarification"):
                    bot_response = format_question_llm(current_symptom, question)
                    # Do not advance question index when unclear
                else:
                    if symptom_id not in session["answers"]:
                        session["answers"][symptom_id] = {"confirmed": True}
                    session["answers"][symptom_id][question_id] = parsed_answer

                    branch = _resolve_question_decision(question, parsed_answer)
                    branch_products = _record_question_products(
                        session=session,
                        entity=current_symptom,
                        entity_type="symptom",
                        question=question,
                        parsed_answer=parsed_answer,
                        branch=branch,
                    )
                    _record_question_decision_trace(
                        session=session,
                        entity=current_symptom,
                        entity_type="symptom",
                        question=question,
                        parsed_answer=parsed_answer,
                        branch=branch,
                        branch_products=branch_products,
                    )

                    advance_symptom, next_question_index = _resolve_next_question_position(
                        question_idx=question_idx,
                        questions=questions,
                        branch=branch,
                    )

                    if not advance_symptom and next_question_index < len(questions):
                        session["current_question_index"] = next_question_index
                        next_question = questions[next_question_index]
                        bot_response = format_question_llm(current_symptom, next_question)
                    else:
                        session["current_symptom_index"] = symptom_idx + 1
                        session["current_question_index"] = 0
                        session["state"] = "checking_symptom"
                        bot_response = get_next_symptom_question_llm(session)

    elif not bot_response and state in {"recommendations", "follow_up"}:
        result = await handle_follow_up_question_async(session, user_message)
        followup_suggestions = result.followup_suggestions or None

        if result.action == "reset":
            case = session.get("case")
            session.clear()
            session.update(session_manager.init_session())
            session["case"] = case
            bot_response = result.bot_response or "Session reset. Please tell me what health condition you're dealing with."

        elif result.action == "restart_flow":
            bot_response = (
                "Recommendations were already provided. If you need clarification, ask a follow-up question.\n\n"
                "Examples:\n"
                "• What is Acetaminophen?\n"
                "• What are the warnings for Ibuprofen?\n"
                "• How should I do the Rest remedy?\n\n"
                "To begin a new consultation, type restart."
            )

            if user_message.lower().strip() in ["restart", "start over", "new", "reset"]:
                case = session.get("case")
                session.clear()
                session.update(session_manager.init_session())
                session["case"] = case
                bot_response = "Session reset. Please tell me what health condition you're dealing with."
                followup_suggestions = None

        else:
            bot_response = result.bot_response or ""

    assistant_turn = ChatTurn(
        count=turn_number,
        role="assistant",
        content=bot_response,
        timestamp=datetime.now(timezone.utc),
    )
    chat_turns.append(assistant_turn)

    if session_id:
        session_manager.save_message(session_id, "assistant", bot_response)

    logger.info(f"Case 1 response state: {session.get('state')}")
    return ChatNormalResponse(mode="normal", message=bot_response, followup_suggestions=followup_suggestions)
