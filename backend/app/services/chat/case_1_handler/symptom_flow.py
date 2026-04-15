"""
Symptom flow (Case 1 extension).

File:
    backend/app/services/chat/case_1_handler/symptom_flow.py

Handles the conversation flow when user starts with a symptom (not a known health condition).

Concept:
- Symptom <-> Products
- Symptom <-> Remedies

Flow:
1) Identify symptom from user message (or use pre-primed session["symptom"]).
2) Confirm symptom (yes/no) unless already confirmed.
3) Ask symptom-configured questions (same branching rules as health_issue_flow).
4) Ask product/remedy qualifier questions (NEW) to ensure option is relevant.
5) Ask inclusion questions for linked products/remedies (yes/no).
   - If user says YES: record into session["selected_options"] (yes only) and ask follow-up questions (if any).
6) Move to recommendations.

✅ Updates in this version:
- Adds a new state: asking_option_qualifiers
- Adds LLM-generated qualifier question(s) for each option (product/remedy) BEFORE inclusion.
- Does NOT spoil your existing logic (symptom confirmation, symptom questions, inclusion, followups, red flags, dedupe).
- Keeps admin-configured prompts intact; qualifiers only appear when needed.
- Stores symptom‑specific foods in session when moving to recommendations (for use in prescription preview and follow‑up).
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Literal

from ....core.blocking_io import run_blocking_io
from ....orchestrator import get_orchestrator
from ....schemas.chat import ChatApiResponse, ChatNormalResponse, ChatTurn
from ....services.llm_service import llm_service
from ..followup import find_entity_mentions
from ..session_manager import get_session_manager
from ..recommendation import get_recommendation_service
from ..recommendation.data_fetchers import get_symptom_foods  # <-- ADDED
from ..post_recomendation_service import handle_follow_up_question_async

logger = logging.getLogger(__name__)

_RE_EMERGENCY = re.compile(
    r"\b(shortness of breath|difficulty breathing|trouble breathing|can't breathe|cannot breathe|"
    r"chest pain|fainting|passed out|blue lips|confusion|seizure|severe headache|high fever)\b",
    re.IGNORECASE,
)
_RE_QUESTION_PLACEHOLDER_NAME = re.compile(r"^question[\s_-]*\d*$", re.IGNORECASE)

OptionType = Literal["product", "remedy"]


# -----------------------------------------------------------------------------
# BASIC HELPERS
# -----------------------------------------------------------------------------
def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _dataset(name: str) -> list[dict]:
    ds = get_orchestrator().get_dataset(name) or []
    return ds if isinstance(ds, list) else []


def _is_yes(value: object) -> bool:
    s = _clean_text(value).lower()
    return s in {"yes", "true", "1"}


def _is_no(value: object) -> bool:
    s = _clean_text(value).lower()
    return s in {"no", "false", "0"}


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


# -----------------------------------------------------------------------------
# RED FLAGS (mirrors health_issue_flow style)
# -----------------------------------------------------------------------------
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
    """
    Red flag detection for symptom track:
    - If symptom has red_flag_ids -> match linked symptoms
    - fallback: emergency keyword detection
    """
    msg = (user_message or "").strip()
    if not msg:
        return None

    symptom = session.get("symptom", {}) or {}
    red_flag_ids = symptom.get("red_flag_ids", []) or []

    recommendation_service = get_recommendation_service()
    red_flags = recommendation_service.get_red_flags_by_ids(red_flag_ids) if red_flag_ids else []

    if red_flags:
        symptoms = _dataset("symptoms")
        matched = find_entity_mentions(
            msg,
            symptoms,
            name_keys=("name",),
            alias_keys=("synonyms", "patient_phrases"),
        )
        matched_ids = {s.get("id") for s in matched if isinstance(s, dict) and s.get("id")}
        for rf in red_flags:
            linked = rf.get("linked_symptoms") or []
            linked_ids = {l.get("symptom_id") for l in linked if isinstance(l, dict)}
            if matched_ids & linked_ids:
                return _build_red_flag_response(rf)

    if _RE_EMERGENCY.search(msg):
        if red_flags:
            urgency_rank = {"emergency": 3, "urgent": 2, "clinician_soon": 1}
            best = max(red_flags, key=lambda rf: urgency_rank.get(rf.get("urgency", "urgent"), 0))
            return _build_red_flag_response(best)
        return _build_red_flag_response(None)

    return None


# -----------------------------------------------------------------------------
# QUESTION BRANCHING (same as health_issue_flow)
# -----------------------------------------------------------------------------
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


def _resolve_question_branch(question: dict, parsed_answer: dict) -> dict:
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

            next_question_id = _clean_text(decision.get("next_question_id")) or None
            if "next_question_id" not in merged_decision and next_question_id:
                merged_decision["next_question_id"] = next_question_id

            if "stop_questions" not in merged_decision and decision.get("stop_questions") is not None:
                merged_decision["stop_questions"] = bool(decision.get("stop_questions"))
                if merged_decision["stop_questions"]:
                    merged_decision["ask_next"] = False
                    continue

            if "ask_next" not in merged_decision and decision.get("ask_next") is not None:
                merged_decision["ask_next"] = decision.get("ask_next") is not False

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


def format_question_llm(entity: dict, question: dict) -> str:
    """
    Keep admin-configured question text as-is (avoid LLM drift).
    Add options/units scaffolding if needed.
    """
    entity_name = _clean_text(entity.get("name")) or "this"
    question_text = _clean_text(question.get("text"))
    question_type = _clean_text(question.get("type")) or "free_text"
    options = question.get("options", []) or []
    units = _clean_text(question.get("units"))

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

    return llm_service.rephrase_followup_question(
        symptom_name=entity_name,
        question_text=f"Can you tell me more about your {entity_name}?",
        question_type=question_type,
        options=options,
    )


def _is_question_placeholder_symptom(symptom: dict) -> bool:
    symptom_id = _clean_text(symptom.get("id")).lower()
    symptom_name = _clean_text(symptom.get("name")).lower()
    if symptom_id.startswith("sym_question_"):
        return True
    return bool(_RE_QUESTION_PLACEHOLDER_NAME.match(symptom_name))


# -----------------------------------------------------------------------------
# SYMPTOM RESOLUTION / CONFIRMATION
# -----------------------------------------------------------------------------
def _search_symptom_from_message(user_message: str) -> dict | None:
    """
    Symptom search using dataset + mention finding.
    """
    msg = (user_message or "").strip()
    if not msg:
        return None

    symptoms = _dataset("symptoms")
    matched = find_entity_mentions(
        msg,
        symptoms,
        name_keys=("name",),
        alias_keys=("synonyms", "patient_phrases"),
    )
    return matched[0] if matched else None


def _ensure_confirmed_symptom_in_session(session: dict, symptom: dict, user_context: str = "") -> None:
    """
    Ensure:
    - session["confirmed_symptoms"] includes this symptom
    - session["answers"][symptom_id] exists with {"confirmed": True}
    This enables the structured recommendation builder to treat symptom as confirmed.
    """
    sid = _clean_text(symptom.get("id"))
    if not sid:
        return

    confirmed = session.get("confirmed_symptoms") or []
    if not isinstance(confirmed, list):
        confirmed = []

    exists = False
    for item in confirmed:
        if isinstance(item, dict) and _clean_text(item.get("id")) == sid:
            exists = True
            # preserve any newer user_context
            if user_context and not _clean_text(item.get("user_context")):
                item["user_context"] = user_context
            break

    if not exists:
        sym_copy = dict(symptom)
        if user_context:
            sym_copy["user_context"] = user_context
        confirmed.append(sym_copy)

    session["confirmed_symptoms"] = confirmed
    session.setdefault("answers", {})
    session["answers"].setdefault(sid, {"confirmed": True})


# -----------------------------------------------------------------------------
# OPTION QUEUE (Symptom <-> Products/Remedies)
# -----------------------------------------------------------------------------
def _resolve_product_name(product_id: str) -> str:
    if not product_id:
        return ""
    for p in _dataset("products"):
        if _clean_text(p.get("id")) == product_id:
            return _clean_text(p.get("name")) or product_id
    return product_id


def _resolve_remedy_name(remedy_id: str) -> str:
    if not remedy_id:
        return ""
    for r in _dataset("remedies"):
        if _clean_text(r.get("id")) == remedy_id:
            return _clean_text(r.get("name")) or remedy_id
    return remedy_id


def _build_option_prompt(option_type: str, name: str, reason: str, symptom_name: str) -> str:
    if option_type == "product":
        intro = f"Based on your symptom, **{name}** is one option that may be worth considering."
    else:
        intro = f"Another option for **{symptom_name}** is the remedy **{name}**."

    if reason:
        intro += f" {reason}"

    if option_type == "product":
        question = "Would you like me to include it in your plan?"
    else:
        question = "Would you like me to include this remedy in your plan as well?"

    return f"{intro}\n\n{question}"


def _build_option_queue_from_symptom(symptom: dict) -> list[dict]:
    """
    Build a unified queue of options from symptom-linked products and remedies.

    Each option:
      {
        "type": "product"|"remedy",
        "id": "...",
        "name": "...",
        "prompt": "...",
        "meta": {...},                  # mapping row
        "followup_questions": [...]
      }

    NEW in this version:
      - adds "qualifier_questions" key if present in dataset rows (optional)
        (we will also generate a fallback LLM qualifier question if missing)
    """
    queue: list[dict] = []

    linked_products = symptom.get("linked_products") or []
    if isinstance(linked_products, list):
        for row in linked_products:
            if not isinstance(row, dict):
                continue
            pid = _clean_text(row.get("product_id"))
            if not pid:
                continue

            name = _clean_text(row.get("name")) or _resolve_product_name(pid)
            reason = _clean_text(row.get("reason"))
            prompt = _clean_text(row.get("prompt"))

            if not prompt:
                prompt = _build_option_prompt("product", name, reason, _clean_text(symptom.get("name")) or "your symptom")

            followups = row.get("followup_questions") or []
            qualifiers = row.get("qualifier_questions") or []  # optional admin-configured qualifiers

            queue.append(
                {
                    "type": "product",
                    "id": pid,
                    "name": name,
                    "prompt": prompt,
                    "meta": row,
                    "qualifier_questions": qualifiers if isinstance(qualifiers, list) else [],
                    "followup_questions": followups if isinstance(followups, list) else [],
                }
            )

    linked_remedies = symptom.get("linked_remedies") or []
    if isinstance(linked_remedies, list):
        for row in linked_remedies:
            if not isinstance(row, dict):
                continue
            rid = _clean_text(row.get("remedy_id"))
            if not rid:
                continue

            name = _clean_text(row.get("name")) or _resolve_remedy_name(rid)
            reason = _clean_text(row.get("reason"))
            prompt = _clean_text(row.get("prompt"))

            if not prompt:
                prompt = _build_option_prompt("remedy", name, reason, _clean_text(symptom.get("name")) or "your symptom")

            followups = row.get("followup_questions") or []
            qualifiers = row.get("qualifier_questions") or []  # optional admin-configured qualifiers

            queue.append(
                {
                    "type": "remedy",
                    "id": rid,
                    "name": name,
                    "prompt": prompt,
                    "meta": row,
                    "qualifier_questions": qualifiers if isinstance(qualifiers, list) else [],
                    "followup_questions": followups if isinstance(followups, list) else [],
                }
            )

    return queue


def _selected_options_index(session: dict) -> set[tuple[str, str, str]]:
    """
    Build a set of unique keys for existing selected_options to prevent duplicates.
    Key: (symptom_id, option_type, option_id)
    """
    out: set[tuple[str, str, str]] = set()
    raw = session.get("selected_options") or []
    if not isinstance(raw, list):
        return out
    for item in raw:
        if not isinstance(item, dict):
            continue
        sid = _clean_text(item.get("symptom_id"))
        otype = _clean_text(item.get("option_type")).lower()
        oid = _clean_text(item.get("option_id"))
        if sid and otype and oid:
            out.add((sid, otype, oid))
    return out


def _record_selected_option(session: dict, symptom: dict, option: dict, user_answer: str) -> None:
    """
    Store "selected" items in session['selected_options'].
    ✅ Deduplicated
    ✅ Stores only yes/true/1 as accepted (but still keeps answer field)
    """
    sid = _clean_text(symptom.get("id")) or "unknown"
    sname = _clean_text(symptom.get("name")) or "Unknown Symptom"
    otype = _clean_text(option.get("type")).lower()
    oid = _clean_text(option.get("id"))
    oname = _clean_text(option.get("name")) or oid

    if not oid or otype not in {"product", "remedy"}:
        return

    selected = session.get("selected_options") or []
    if not isinstance(selected, list):
        selected = []

    existing_keys = _selected_options_index(session)
    key = (sid, otype, oid)

    # Only append if not already present
    if key not in existing_keys:
        selected.append(
            {
                "symptom_id": sid,
                "symptom_name": sname,
                "option_type": otype,
                "option_id": oid,
                "option_name": oname,
                "answer": user_answer,
                "meta": option.get("meta") or {},
            }
        )
        session["selected_options"] = selected
    else:
        # If exists, update answer/meta if needed (keep latest yes)
        for item in selected:
            if not isinstance(item, dict):
                continue
            if (
                _clean_text(item.get("symptom_id")) == sid
                and _clean_text(item.get("option_type")).lower() == otype
                and _clean_text(item.get("option_id")) == oid
            ):
                # prefer yes if any time user said yes
                if _is_yes(user_answer):
                    item["answer"] = "yes"
                # merge meta if empty
                if not isinstance(item.get("meta"), dict) or not item.get("meta"):
                    item["meta"] = option.get("meta") or {}
                break
        session["selected_options"] = selected


# -----------------------------------------------------------------------------
# OPTION QUALIFIERS (NEW)
# -----------------------------------------------------------------------------
def _record_option_qualifier_answer(session: dict, symptom: dict, option: dict, qid: str, parsed_answer: dict) -> None:
    """
    Store qualifier answers (pre-inclusion) in session['answers'] to keep compatibility with builder.
    """
    sid = _clean_text(symptom.get("id")) or "unknown"
    option_key = f"{_clean_text(option.get('type'))}:{_clean_text(option.get('id'))}"

    session.setdefault("answers", {})
    session["answers"].setdefault(sid, {"confirmed": True})
    oq = session["answers"][sid].setdefault("option_qualifier_answers", {})
    oq.setdefault(option_key, {})
    oq[option_key][_clean_text(qid) or f"qual_{datetime.now(timezone.utc).timestamp()}"] = parsed_answer


def _exclude_option(session: dict, option: dict) -> None:
    """
    Mark option excluded so it will be skipped in inclusion/followups.
    """
    excluded = session.get("excluded_options") or []
    if not isinstance(excluded, list):
        excluded = []
    key = f"{_clean_text(option.get('type'))}:{_clean_text(option.get('id'))}"
    if key and key not in excluded:
        excluded.append(key)
    session["excluded_options"] = excluded


def _is_option_excluded(session: dict, option: dict) -> bool:
    excluded = session.get("excluded_options") or []
    if not isinstance(excluded, list):
        return False
    key = f"{_clean_text(option.get('type'))}:{_clean_text(option.get('id'))}"
    return key in excluded


def _llm_generate_single_qualifier_question(symptom: dict, option: dict) -> dict:
    """
    Generate ONE yes/no qualifier question for an option using the existing LLM service.
    This does NOT change your admin prompts; it's only a pre-check before asking include/not.
    """
    symptom_name = _clean_text((symptom or {}).get("name")) or "your symptom"
    option_type = _clean_text(option.get("type")) or "option"
    option_name = _clean_text(option.get("name")) or _clean_text(option.get("id")) or "this option"

    # We use rephrase_followup_question (already available) to avoid adding new llm_service APIs.
    # The goal is to ask a "relevance check" question.
    text = llm_service.rephrase_followup_question(
        symptom_name=symptom_name,
        question_text=(
            f"Before I suggest {option_name}, I want to make sure it fits what the user is dealing with. "
            f"Write one warm yes/no question that checks whether this {option_type} seems relevant to {symptom_name}."
        ),
        question_type="yes_no",
        options=[],
    )

    # Normalize into your question schema
    return {
        "id": "auto_qualifier",
        "text": _clean_text(text) or (
            f"Before I suggest **{option_name}**, can I check whether it sounds relevant to what you're experiencing with **{symptom_name}**?"
        ),
        "type": "yes_no",
        "on_no": {"stop_questions": True, "exclude_option": True},
    }


def _get_option_qualifiers(symptom: dict, option: dict) -> list[dict]:
    """
    Get qualifier questions for an option:
    - Use admin-configured "qualifier_questions" if provided.
    - Otherwise generate ONE LLM yes/no qualifier question.
    """
    qs = option.get("qualifier_questions") or []
    if isinstance(qs, list) and qs:
        return qs
    return [_llm_generate_single_qualifier_question(symptom, option)]


# -----------------------------------------------------------------------------
# SYMPTOM FOODS STORAGE (NEW)
# -----------------------------------------------------------------------------
def _save_symptom_foods_to_session(session: dict) -> None:
    """Fetch symptom‑specific foods and store them in session (as link dicts)."""
    symptom = session.get("symptom") or {}
    symptom_id = symptom.get("id")
    if not symptom_id:
        return

    include_foods, avoid_foods = get_symptom_foods([symptom_id])

    def _to_link(food: dict) -> dict:
        link_data = food.get("_link_data", {})
        return {
            "food_id": food["id"],
            "reason": link_data.get("reason"),
            "notes": link_data.get("notes"),
            "priority": link_data.get("priority", 5),
            "doc_text": link_data.get("doc_text"),
        }

    session["foods_to_include"] = [_to_link(f) for f in include_foods]
    session["foods_to_avoid"] = [_to_link(f) for f in avoid_foods]
    logger.info(f"Saved {len(include_foods)} include and {len(avoid_foods)} avoid foods for symptom {symptom_id}")


# -----------------------------------------------------------------------------
# PROMPTS
# -----------------------------------------------------------------------------
def format_recommendations_llm(session: dict) -> str:
    symptom = session.get("symptom", {}) or {}
    symptom_name = _clean_text(symptom.get("name")) or "your symptom"
    return (
        "Please wait while I am going to suggest your prescription.\n\n"
        f"Preparing recommendations for **{symptom_name}**…"
    )


def get_next_step_prompt(session: dict) -> str:
    """
    Decide what to ask next based on state + indexes.
    """
    state = session.get("state", "initial")

    if state == "checking_symptom":
        symptom = session.get("symptom", {}) or {}
        return llm_service.rephrase_symptom_check(
            symptom_name=symptom.get("name", "this symptom"),
            health_issue_name="your concern",
            is_first_symptom=True,
            symptom_overview=symptom.get("overview", ""),
        )

    if state == "asking_symptom_questions":
        symptom = session.get("symptom", {}) or {}
        questions = symptom.get("questions", []) or []
        qidx = session.get("current_question_index", 0)
        if questions and qidx < len(questions):
            return format_question_llm(symptom, questions[qidx])

    # NEW: qualifier questions before inclusion
    if state == "asking_option_qualifiers":
        symptom = session.get("symptom", {}) or {}
        queue = session.get("option_queue", []) or []
        oidx = session.get("current_option_index", 0)
        qidx = session.get("current_option_qualifier_index", 0)

        if isinstance(queue, list) and oidx < len(queue):
            option = queue[oidx]

            # if already excluded, skip forward
            if _is_option_excluded(session, option):
                return ""  # caller will advance

            qualifiers = _get_option_qualifiers(symptom, option)
            if isinstance(qualifiers, list) and qidx < len(qualifiers):
                return format_question_llm({"name": option.get("name")}, qualifiers[qidx])

    if state == "asking_option_inclusion":
        queue = session.get("option_queue", []) or []
        oidx = session.get("current_option_index", 0)
        if isinstance(queue, list) and oidx < len(queue):
            prompt = _clean_text(queue[oidx].get("prompt"))
            if prompt:
                return prompt
            option = queue[oidx]
            option_name = _clean_text(option.get("name")) or "this option"
            option_type = _clean_text(option.get("type")) or "option"
            symptom = session.get("symptom", {}) or {}
            symptom_name = _clean_text(symptom.get("name")) or "your symptom"
            if option_type == "remedy":
                return (
                    f"Another option for **{symptom_name}** is the remedy **{option_name}**.\n\n"
                    "Would you like me to include this remedy in your plan as well?"
                )
            return (
                f"Based on your symptom, **{option_name}** is one option that may be worth considering.\n\n"
                "Would you like me to include it in your plan?"
            )

    if state == "asking_option_followups":
        queue = session.get("option_queue", []) or []
        oidx = session.get("current_option_index", 0)
        fqidx = session.get("current_option_followup_index", 0)
        if isinstance(queue, list) and oidx < len(queue):
            option = queue[oidx]
            followups = option.get("followup_questions") or []
            if isinstance(followups, list) and fqidx < len(followups):
                return format_question_llm({"name": option.get("name")}, followups[fqidx])

    session["state"] = "recommendations"
    # Save foods before showing recommendations
    _save_symptom_foods_to_session(session)
    return format_recommendations_llm(session)


# -----------------------------------------------------------------------------
# MAIN HANDLER
# -----------------------------------------------------------------------------
async def handle_symptom_case1(
    session: dict,
    user_message: str,
    turn_number: int,
    chat_turns: list,
    session_id: str = "",
) -> ChatApiResponse:
    """
    Symptom-only flow entry point.
    Mirrors health_issue_flow.handle_case1 signature/behavior.
    """
    session_manager = get_session_manager()

    session.setdefault("answers", {})
    session.setdefault("selected_options", [])

    # NEW session defaults for qualifier flow (safe/no-op if unused)
    session.setdefault("excluded_options", [])
    session.setdefault("current_option_qualifier_index", 0)

    state = session.get("state", "initial")
    bot_response = ""
    followup_suggestions: list[str] | None = None

    logger.info(f"Symptom Case1 state: {state}")

    # Red-flag detection during intake/questioning
    if state in {
        "initial",
        "checking_symptom",
        "asking_symptom_questions",
        "asking_option_qualifiers",
        "asking_option_inclusion",
        "asking_option_followups",
    }:
        red_flag_msg = _detect_red_flag_message(user_message, session)
        if red_flag_msg:
            bot_response = red_flag_msg
            state = session.get("state", state)

    # 1) INITIAL: resolve symptom (or use primed session["symptom"])
    if not bot_response and state == "initial":
        symptom = session.get("symptom")
        if not isinstance(symptom, dict) or not _clean_text(symptom.get("id")):
            symptom = _search_symptom_from_message(user_message)

        if symptom:
            # attach user context if present
            symptom = dict(symptom)
            if (user_message or "").strip():
                symptom.setdefault("user_context", (user_message or "").strip())

            session["case"] = 1
            # ✅ Force case_1_track to "symptom"
            session["case_1_track"] = "symptom"
            logger.info(f"Symptom flow: set case_1_track to symptom for session {session_id}")

            session["symptom"] = symptom
            session["symptom_id"] = symptom.get("id")
            session["state"] = "checking_symptom"

            # Prebuild option queue (products/remedies)
            session["option_queue"] = _build_option_queue_from_symptom(symptom)
            session["current_option_index"] = 0
            session["current_option_followup_index"] = 0
            session["current_option_qualifier_index"] = 0
            session["excluded_options"] = []

            # If symptom is placeholder/question node, skip yes/no confirmation
            if _is_question_placeholder_symptom(symptom) and (symptom.get("questions") or []):
                _ensure_confirmed_symptom_in_session(
                    session, symptom, user_context=_clean_text(symptom.get("user_context"))
                )
                session["state"] = "asking_symptom_questions"
                session["current_question_index"] = 0

            bot_response = get_next_step_prompt(session)
        else:
            bot_response = (
                "I couldn't identify a specific symptom from your message.\n\n"
                "Could you describe it more clearly?\n"
                'Examples: "headache", "fever", "cough", "nausea", "stomach pain".'
            )

    # 2) CHECKING_SYMPTOM: confirm yes/no
    elif not bot_response and state == "checking_symptom":
        symptom = session.get("symptom", {}) or {}
        is_yes = llm_service.parse_yes_no_answer(user_message)

        if is_yes is None:
            bot_response = get_next_step_prompt(session)
        elif is_yes is False:
            # restart symptom detection
            session["state"] = "initial"
            session.pop("symptom", None)
            session.pop("symptom_id", None)
            session.pop("option_queue", None)
            session.pop("current_option_index", None)
            session.pop("current_option_followup_index", None)
            session.pop("current_option_qualifier_index", None)
            session.pop("current_question_index", None)
            session.pop("excluded_options", None)
            bot_response = (
                "Okay — what symptom are you experiencing instead?\n"
                'Examples: "cough", "headache", "rash", "sore throat".'
            )
        else:
            # mark symptom confirmed for structured builder compatibility
            _ensure_confirmed_symptom_in_session(session, symptom, user_context=(user_message or "").strip())

            questions = symptom.get("questions", []) or []
            if questions:
                session["state"] = "asking_symptom_questions"
                session["current_question_index"] = 0
                bot_response = get_next_step_prompt(session)
            else:
                # NEW: go through qualifiers before inclusion
                session["state"] = "asking_option_qualifiers"
                session["current_option_index"] = 0
                session["current_option_qualifier_index"] = 0
                session["current_option_followup_index"] = 0
                bot_response = get_next_step_prompt(session)

    # 3) ASKING_SYMPTOM_QUESTIONS
    elif not bot_response and state == "asking_symptom_questions":
        symptom = session.get("symptom", {}) or {}
        questions = symptom.get("questions", []) or []
        qidx = session.get("current_question_index", 0)

        if qidx < len(questions):
            question = questions[qidx]
            question_id = question.get("id", f"q{qidx}")
            question_type = question.get("type", "free_text")
            options = question.get("options", [])

            parsed_answer = await run_blocking_io(llm_service.parse_answer, user_message, question_type, options)

            if parsed_answer.get("needs_clarification"):
                bot_response = format_question_llm(symptom, question)
            else:
                sid = _clean_text(symptom.get("id")) or "unknown"
                session["answers"].setdefault(sid, {"confirmed": True})
                session["answers"][sid][question_id] = parsed_answer

                branch = _resolve_question_branch(question, parsed_answer)
                advance, next_qidx = _resolve_next_question_position(qidx, questions, branch)

                if not advance and next_qidx < len(questions):
                    session["current_question_index"] = next_qidx
                    bot_response = format_question_llm(symptom, questions[next_qidx])
                else:
                    # NEW: move to qualifiers (not directly inclusion)
                    session["state"] = "asking_option_qualifiers"
                    session["current_option_index"] = 0
                    session["current_option_qualifier_index"] = 0
                    session["current_option_followup_index"] = 0
                    bot_response = get_next_step_prompt(session)
        else:
            session["state"] = "asking_option_qualifiers"
            session["current_option_index"] = 0
            session["current_option_qualifier_index"] = 0
            session["current_option_followup_index"] = 0
            bot_response = get_next_step_prompt(session)

    # 4) ASKING_OPTION_QUALIFIERS (NEW)
    elif not bot_response and state == "asking_option_qualifiers":
        symptom = session.get("symptom", {}) or {}
        queue = session.get("option_queue", []) or []
        oidx = session.get("current_option_index", 0)
        qidx = session.get("current_option_qualifier_index", 0)

        # end of queue => move to inclusion stage (starting from 0 and skipping excluded)
        if not isinstance(queue, list) or oidx >= len(queue):
            session["state"] = "asking_option_inclusion"
            session["current_option_index"] = 0
            session["current_option_followup_index"] = 0
            bot_response = get_next_step_prompt(session)
        else:
            option = queue[oidx]

            # skip excluded options immediately
            if _is_option_excluded(session, option):
                session["current_option_index"] = oidx + 1
                session["current_option_qualifier_index"] = 0
                bot_response = get_next_step_prompt(session)
            else:
                qualifiers = _get_option_qualifiers(symptom, option)

                # if no qualifiers for this option, proceed to next option
                if not isinstance(qualifiers, list) or not qualifiers:
                    session["current_option_index"] = oidx + 1
                    session["current_option_qualifier_index"] = 0
                    bot_response = get_next_step_prompt(session)
                elif qidx >= len(qualifiers):
                    # done qualifiers for this option -> move to next option
                    session["current_option_index"] = oidx + 1
                    session["current_option_qualifier_index"] = 0
                    bot_response = get_next_step_prompt(session)
                else:
                    question = qualifiers[qidx]
                    qid = question.get("id", f"qual_q{qidx}")
                    qtype = question.get("type", "yes_no")
                    qopts = question.get("options", [])

                    parsed_answer = await run_blocking_io(llm_service.parse_answer, user_message, qtype, qopts)

                    if parsed_answer.get("needs_clarification"):
                        bot_response = format_question_llm({"name": option.get("name")}, question)
                    else:
                        _record_option_qualifier_answer(session, symptom, option, qid=qid, parsed_answer=parsed_answer)

                        branch = _resolve_question_branch(question, parsed_answer)

                        # If user said NO and branch asks to exclude option, exclude it
                        if parsed_answer.get("value") is False and isinstance(branch, dict) and branch.get("exclude_option"):
                            _exclude_option(session, option)
                            session["current_option_index"] = oidx + 1
                            session["current_option_qualifier_index"] = 0
                            bot_response = get_next_step_prompt(session)
                        else:
                            # move to next qualifier question for same option
                            advance, next_qidx = _resolve_next_question_position(qidx, qualifiers, branch)
                            if not advance and next_qidx < len(qualifiers):
                                session["current_option_qualifier_index"] = next_qidx
                                bot_response = format_question_llm({"name": option.get("name")}, qualifiers[next_qidx])
                            else:
                                session["current_option_index"] = oidx + 1
                                session["current_option_qualifier_index"] = 0
                                bot_response = get_next_step_prompt(session)

    # 5) ASKING_OPTION_INCLUSION
    elif not bot_response and state == "asking_option_inclusion":
        symptom = session.get("symptom", {}) or {}
        queue = session.get("option_queue", []) or []
        oidx = session.get("current_option_index", 0)

        # Skip excluded options here as well (safety)
        while isinstance(queue, list) and oidx < len(queue) and _is_option_excluded(session, queue[oidx]):
            oidx += 1
        session["current_option_index"] = oidx

        if not isinstance(queue, list) or oidx >= len(queue):
            session["state"] = "recommendations"
            # Save foods before showing recommendations
            _save_symptom_foods_to_session(session)
            bot_response = format_recommendations_llm(session)
        else:
            option = queue[oidx]
            is_yes = llm_service.parse_yes_no_answer(user_message)

            if is_yes is None:
                bot_response = _clean_text(option.get("prompt"))
            elif is_yes is False:
                # skip -> next option
                session["current_option_index"] = oidx + 1
                session["current_option_followup_index"] = 0
                bot_response = get_next_step_prompt(session)
            else:
                # include -> record selection (yes)
                _record_selected_option(session, symptom, option, user_answer="yes")

                followups = option.get("followup_questions") or []
                if isinstance(followups, list) and followups:
                    session["state"] = "asking_option_followups"
                    session["current_option_followup_index"] = 0
                    bot_response = format_question_llm({"name": option.get("name")}, followups[0])
                else:
                    session["current_option_index"] = oidx + 1
                    session["current_option_followup_index"] = 0
                    bot_response = get_next_step_prompt(session)

    # 6) ASKING_OPTION_FOLLOWUPS
    elif not bot_response and state == "asking_option_followups":
        symptom = session.get("symptom", {}) or {}
        queue = session.get("option_queue", []) or []
        oidx = session.get("current_option_index", 0)
        fqidx = session.get("current_option_followup_index", 0)

        if not isinstance(queue, list) or oidx >= len(queue):
            session["state"] = "recommendations"
            # Save foods before showing recommendations
            _save_symptom_foods_to_session(session)
            bot_response = format_recommendations_llm(session)
        else:
            option = queue[oidx]
            followups = option.get("followup_questions") or []

            if not isinstance(followups, list) or fqidx >= len(followups):
                # finished followups -> move back to inclusion (next option)
                session["state"] = "asking_option_inclusion"
                session["current_option_index"] = oidx + 1
                session["current_option_followup_index"] = 0
                bot_response = get_next_step_prompt(session)
            else:
                question = followups[fqidx]
                qid = question.get("id", f"opt_q{fqidx}")
                qtype = question.get("type", "free_text")
                qopts = question.get("options", [])

                parsed_answer = await run_blocking_io(llm_service.parse_answer, user_message, qtype, qopts)

                if parsed_answer.get("needs_clarification"):
                    bot_response = format_question_llm({"name": option.get("name")}, question)
                else:
                    sid = _clean_text(symptom.get("id")) or "unknown"
                    option_key = f"{_clean_text(option.get('type'))}:{_clean_text(option.get('id'))}"

                    session["answers"].setdefault(sid, {"confirmed": True})
                    soa = session["answers"][sid].setdefault("selected_option_answers", {})
                    soa.setdefault(option_key, {})
                    soa[option_key][qid] = parsed_answer

                    branch = _resolve_question_branch(question, parsed_answer)
                    advance, next_fqidx = _resolve_next_question_position(fqidx, followups, branch)

                    if not advance and next_fqidx < len(followups):
                        session["current_option_followup_index"] = next_fqidx
                        bot_response = format_question_llm({"name": option.get("name")}, followups[next_fqidx])
                    else:
                        # finish followups -> next option
                        session["state"] = "asking_option_inclusion"
                        session["current_option_index"] = oidx + 1
                        session["current_option_followup_index"] = 0
                        bot_response = get_next_step_prompt(session)

    # 7) RECOMMENDATIONS (post recommendation followups)
    elif not bot_response and state in {"recommendations", "follow_up"}:
        result = await handle_follow_up_question_async(session, user_message)
        followup_suggestions = result.followup_suggestions or None

        if result.action == "reset":
            case = session.get("case")
            track = session.get("case_1_track")
            session.clear()
            session.update(session_manager.init_session())
            if case:
                session["case"] = case
            if track:
                session["case_1_track"] = track
            bot_response = result.bot_response or "Session reset. Please tell me what symptom you're dealing with."

        elif result.action == "restart_flow":
            bot_response = (
                "Recommendations were already provided. If you need clarification, ask a follow-up question.\n\n"
                "Examples:\n"
                "• What is this product?\n"
                "• What are the warnings?\n"
                "• How should I do this remedy?\n\n"
                "To begin a new consultation, type restart."
            )

            if user_message.lower().strip() in {"restart", "start over", "new", "reset"}:
                case = session.get("case")
                track = session.get("case_1_track")
                session.clear()
                session.update(session_manager.init_session())
                if case:
                    session["case"] = case
                if track:
                    session["case_1_track"] = track
                bot_response = "Session reset. Please tell me what symptom you're dealing with."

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

    logger.info(f"Symptom Case1 response state: {session.get('state')}")
    return ChatNormalResponse(mode="normal", message=bot_response, followup_suggestions=followup_suggestions)
