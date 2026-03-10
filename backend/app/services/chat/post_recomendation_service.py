# app/services/chat/post_recomendation_service.py
# (kept name "recomendation" to match your request; feel free to rename to post_recommendation_service.py)

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Iterable, Optional

from ...orchestrator import get_orchestrator
from ...schemas.admin import FollowUpResult
from .recommendation import get_recommendation_service
from .followup import build_simple_entity_answer, find_entity_mentions, get_doc_snippet
from .llm_router import route_question, fetch_route_data, format_response
from ..runtime_config_service import get_followup_policy

import logging
import os

logger = logging.getLogger(__name__)

# Feature flag to enable/disable LLM routing
USE_LLM_ROUTER = os.getenv("USE_LLM_ROUTER", "true").lower() == "true"
# Default OFF per product request: do not auto-fallback to regex routing.
ALLOW_REGEX_FALLBACK = os.getenv("ALLOW_REGEX_FALLBACK", "false").lower() == "true"
ENABLE_REMEDY_FOLLOWUP = os.getenv("ENABLE_REMEDY_FOLLOWUP", "true").lower() == "true"
ENABLE_RED_FLAG_FOLLOWUP = os.getenv("ENABLE_RED_FLAG_FOLLOWUP", "false").lower() == "true"
FOLLOWUP_MAX_DEPTH = max(1, int(os.getenv("FOLLOWUP_MAX_DEPTH", "40")))
FOLLOWUP_WORD_SOFT_LIMIT = max(120, min(int(os.getenv("FOLLOWUP_MAX_WORDS", "300")), 350))
FOLLOWUP_WORD_HARD_LIMIT = max(FOLLOWUP_WORD_SOFT_LIMIT, min(int(os.getenv("FOLLOWUP_MAX_WORDS_HARD", "350")), 350))
FOLLOWUP_HISTORY_LIMIT = max(20, int(os.getenv("FOLLOWUP_HISTORY_LIMIT", "120")))
FOLLOWUP_REPEAT_KEYS_LIMIT = max(20, int(os.getenv("FOLLOWUP_REPEAT_KEYS_LIMIT", "300")))
REMEDY_ROUTES = {
    "hi_remedy_relationship",
    "hi_remedy_instructions",
    "baseline_remedies",
    "remedy_details",
    "remedy_disease_relationship",
    "remedy_symptom_relationship",
}
RED_FLAG_ROUTES = {"red_flags"}

# -----------------------
# Intents / detectors
# -----------------------
_RE_PRODUCT_INTENT = re.compile(
    r"\b(product|products|medicine|med|tablet|pill|capsule|syrup|ointment|cream|spray|drops|dose|dosage|mg|side effect|side effects|warning|warnings|ibuprofen|acetaminophen|paracetamol)\b",
    re.IGNORECASE,
)
_RE_REMEDY_INTENT = re.compile(
    r"\b(remedy|remedies|home remedy|home|rest|hydration|water|sleep|stress|heat pack|stretch|diet|exercise|steam|gargle)\b",
    re.IGNORECASE,
)
_RE_FOOD_INTENT = re.compile(
    r"\b(food|foods|diet|eat|eating|nutrition|nutritional|vitamin|mineral|protein|fiber|greens|leafy|fruits|vegetables|grain|oat|tea)\b",
    re.IGNORECASE,
)
_RE_REDFLAG_INTENT = re.compile(
    r"\b(red flag|danger|serious|emergency|doctor|hospital|urgent|when to seek|when should i go|"
    r"shaky|dizzy|faint|fainting|confused|confusion|very high sugar|low sugar|hypoglycemia|hyperglycemia)\b",
    re.IGNORECASE,
)
_RE_CONSULTATION_INTENT = re.compile(
    r"\b(consult|consultation|consult a doctor|book consultation|book a consultation|book a doctor|"
    r"see a doctor|which doctor|doctor recommendation|recommend a doctor|specialist)\b",
    re.IGNORECASE,
)
_RE_TIMELINE_INTENT = re.compile(
    r"\b(how long|timeline|when will|start feeling better|before i improve|improve|recover|recovery)\b",
    re.IGNORECASE,
)
_RE_SYMPTOM_QUERY_INTENT = re.compile(
    r"\b(symptom|symptoms|sign|signs|what were my symptoms|my symptoms|which symptoms)\b",
    re.IGNORECASE,
)
_RE_EXPLAIN_INTENT = re.compile(
    r"\b(why|explain|reason|how did you decide|how you decide|summary|recap|details|tell me more|tell me about|what is this|what is the condition|information about)\b",
    re.IGNORECASE,
)
_RE_RESET_INTENT = re.compile(
    r"\b(reset|start over|restart|new chat|clear session)\b",
    re.IGNORECASE,
)
_RE_PRODUCT_RECOMMENDATION_INTENT = re.compile(
    r"\b(what did you recommend|what (product|products) (do|did|should)|which (product|products)|recommend(ed)?|suggest(ed)?|what should i use|which should i use|for .* symptom.* what did you recommend)\b",
    re.IGNORECASE,
)

# -----------------------
# Relative references (baseline product, the condition, etc.)
# -----------------------
_RE_BASELINE_PRODUCT = re.compile(
    r"\b(baseline product|baseline products|main product|recommended product|the product|suggested product)\b",
    re.IGNORECASE,
)
_RE_BASELINE_REMEDY = re.compile(
    r"\b(baseline remedy|baseline remedies|main remedy|recommended remedy|the remedy|suggested remedy)\b",
    re.IGNORECASE,
)
_RE_THE_CONDITION = re.compile(
    r"\b(the condition|this condition|the disease|this disease|the health issue|my condition|my disease)\b",
    re.IGNORECASE,
)

# -----------------------
# Relationship queries (how does X work with Y, why is X linked to Y)
# -----------------------
_RE_RELATIONSHIP_QUERY = re.compile(
    r"\b(how does|how do|how is|why is|why does|why do|linked with|linked to|related to|work with|help with|affect|connection|relationship|to do with|have to do with|got to do with)\b",
    re.IGNORECASE,
)

# Field-level asks
_RE_DOSAGE = re.compile(r"\b(dose|dosage|mg|how much|how many|amount)\b", re.IGNORECASE)
_RE_HOW_TO_TAKE = re.compile(r"\b(how to take|take it|directions|use it|when to take|how do i use)\b", re.IGNORECASE)
_RE_WARNINGS = re.compile(r"\b(warning|warnings|side effect|side effects|safe|risk|contra|contraindication|avoid)\b", re.IGNORECASE)
_RE_DURATION = re.compile(r"\b(how long|duration|days|weeks)\b", re.IGNORECASE)
_RE_INGREDIENTS = re.compile(r"\b(ingredients?|composition|active ingredient|contents)\b", re.IGNORECASE)
_RE_USES = re.compile(r"\b(uses?|use for|benefit|helps with|indication)\b", re.IGNORECASE)
_RE_INTERACTIONS = re.compile(r"\b(interaction|interactions|with other|combine|together|mix)\b", re.IGNORECASE)
_RE_ALTERNATIVES = re.compile(r"\b(alternative|alternatives|instead|substitute|other options)\b", re.IGNORECASE)
_RE_PRODUCT_CONTEXT_FOLLOWUP = re.compile(
    r"\b(take it|this product|that product|main product|routine|time of day|when should i take|"
    r"how many days|continue this|miss one dose|side effects?)\b",
    re.IGNORECASE,
)
_RE_DIET_MEDICATION_QUERY = re.compile(
    r"\b(control my diet|if i control my diet|diet.*(still need|need).*medication|need medicine|"
    r"without medication|stop medication|avoid medication)\b",
    re.IGNORECASE,
)
_RE_PROGRESSION_QUERY = re.compile(
    r"\b(get worse|worse over time|progress|progression|deteriorate|increase over time)\b",
    re.IGNORECASE,
)

# If user is describing symptoms instead of asking about products/remedies
_RE_SYMPTOM_LIKE = re.compile(
    r"\b(i have|i'm having|my|hurts|pain|fever|cough|vomit|nausea|diarrhea|headache|dizzy|rash|shortness of breath|breathing)\b",
    re.IGNORECASE,
)

_RE_NOISE = re.compile(r"[^\w\s]+", re.UNICODE)
_RE_GENERIC_VAGUE = re.compile(
    r"^(ok|okay|hmm|hmmm|yes|no|why|how|what|details|explain|tell me more|more|continue|go on|next)\??$",
    re.IGNORECASE,
)
_RE_STOPWORDS_FOR_REPEAT = re.compile(
    r"\b(please|kindly|can you|could you|would you|tell me|about|the|a|an|my|me|for|on|to)\b",
    re.IGNORECASE,
)


def _norm(text: str) -> str:
    t = (text or "").strip().lower()
    t = _RE_NOISE.sub(" ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _trim_words(text: str, max_words: int) -> str:
    if max_words <= 0:
        return ""
    words = (text or "").strip().split()
    if len(words) <= max_words:
        return (text or "").strip()
    return " ".join(words[:max_words]).rstrip(" ,.;") + "..."


def _word_count(text: str) -> int:
    return len((text or "").strip().split())


def _normalize_repeat_key(message: str) -> str:
    normalized = _norm(message)
    normalized = _RE_STOPWORDS_FOR_REPEAT.sub(" ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def _token_set(text: str) -> set[str]:
    return set((text or "").split())


def _jaccard(a: str, b: str) -> float:
    ta = _token_set(a)
    tb = _token_set(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(1, len(ta | tb))


def _ensure_followup_state(session: dict) -> None:
    session.setdefault("followup_turn_count", 0)
    session.setdefault("followup_question_log", [])
    session.setdefault("followup_repeat_map", {})
    session.setdefault("followup_last_intent", None)
    session.setdefault("followup_last_route", None)
    session.setdefault("followup_closed", False)


def _session_entity_names(session: dict) -> list[str]:
    names: list[str] = []
    health_issue = session.get("health_issue") or {}
    if health_issue.get("name"):
        names.append(health_issue.get("name"))
    for symptom in session.get("confirmed_symptoms") or []:
        if isinstance(symptom, dict) and symptom.get("name"):
            names.append(symptom.get("name"))
    followup_keys = ["last_mentioned_product", "last_mentioned_symptom"]
    if ENABLE_REMEDY_FOLLOWUP:
        followup_keys.append("last_mentioned_remedy")
    for key in followup_keys:
        value = session.get(key)
        if value:
            names.append(str(value))
    return [n for n in names if n]


def _is_relevant_to_session(session: dict, message: str) -> bool:
    msg_norm = _norm(message)
    if not msg_norm:
        return False
    # Direct intent markers in follow-up domain
    if (
        _RE_PRODUCT_INTENT.search(message)
        or (ENABLE_REMEDY_FOLLOWUP and _RE_REMEDY_INTENT.search(message))
        or _RE_FOOD_INTENT.search(message)
        or _RE_CONSULTATION_INTENT.search(message)
        or (ENABLE_RED_FLAG_FOLLOWUP and _RE_REDFLAG_INTENT.search(message))
        or _RE_TIMELINE_INTENT.search(message)
        or _RE_SYMPTOM_QUERY_INTENT.search(message)
        or _RE_EXPLAIN_INTENT.search(message)
        or _RE_RELATIONSHIP_QUERY.search(message)
        or _RE_BASELINE_PRODUCT.search(message)
        or (ENABLE_REMEDY_FOLLOWUP and _RE_BASELINE_REMEDY.search(message))
        or _RE_THE_CONDITION.search(message)
        or (_RE_PRODUCT_CONTEXT_FOLLOWUP.search(message) and bool(session.get("last_mentioned_product")))
        or _RE_DIET_MEDICATION_QUERY.search(message)
        or _RE_PROGRESSION_QUERY.search(message)
    ):
        return True
    for name in _session_entity_names(session):
        if _norm(name) and _norm(name) in msg_norm:
            return True
    return False


def _classify_followup_intent(message: str) -> str:
    msg = message or ""
    if ENABLE_RED_FLAG_FOLLOWUP and _RE_REDFLAG_INTENT.search(msg):
        return "risk"
    if _RE_CONSULTATION_INTENT.search(msg):
        return "consultation"
    if _RE_TIMELINE_INTENT.search(msg):
        return "timeline"
    if _RE_DIET_MEDICATION_QUERY.search(msg):
        return "lifestyle_medication"
    if _RE_PROGRESSION_QUERY.search(msg):
        return "progression"
    if _RE_PRODUCT_INTENT.search(msg) or _RE_PRODUCT_RECOMMENDATION_INTENT.search(msg):
        return "product_clarification"
    if ENABLE_REMEDY_FOLLOWUP and _RE_REMEDY_INTENT.search(msg):
        return "remedy_clarification"
    if _RE_FOOD_INTENT.search(msg) or re.search(r"\b(lifestyle|sleep|exercise|diet)\b", msg, re.IGNORECASE):
        return "lifestyle"
    if re.search(r"\b(how|mechanism|work|works|pathway)\b", msg, re.IGNORECASE):
        return "mechanism"
    if _RE_EXPLAIN_INTENT.search(msg) or re.search(r"\b(why|what is|what does)\b", msg, re.IGNORECASE):
        return "explanation"
    if _RE_SYMPTOM_LIKE.search(msg):
        return "symptom_update"
    return "unrelated"


def _looks_vague_followup(message: str, session: dict) -> bool:
    normalized = _norm(message)
    if not normalized:
        return True
    tokens = normalized.split()
    if len(tokens) <= 2 and not _is_relevant_to_session(session, normalized):
        return True
    if _RE_GENERIC_VAGUE.match(normalized):
        return True
    # Pronoun-only question with no previous focus is ambiguous.
    if re.search(r"\b(it|this|that|one)\b", normalized, re.IGNORECASE):
        followup_keys = ["last_mentioned_product", "last_mentioned_symptom"]
        if ENABLE_REMEDY_FOLLOWUP:
            followup_keys.append("last_mentioned_remedy")
        if not any(session.get(k) for k in followup_keys):
            return True
    return False


def _best_library_link(session: dict) -> str:
    health_issue = session.get("health_issue") or {}
    hi_id = health_issue.get("id")
    if hi_id:
        return f"/health-issues/{hi_id}"
    return "/library"


def _build_clarifying_followup_prompt(session: dict) -> str:
    suggested = _build_followup_suggestions(session)
    if not suggested:
        suggested = ["Tell me about my condition", "How does this product help?", "When should I consult a doctor?"]

    lines = [
        "I can help, but I need one specific target.",
        (
            "Please ask about your condition, a symptom, a product, or a remedy."
            if ENABLE_REMEDY_FOLLOWUP
            else "Please ask about your condition, a symptom, a product, or a food."
        ),
        "",
        "Try one of these:",
    ]
    for q in suggested[:3]:
        lines.append(f"• {q}")
    return "\n".join(lines).strip()


def _is_generic_router_fallback(text: str) -> bool:
    normalized = _norm(text)
    return (
        "i couldn t map that follow up clearly" in normalized
        or "please ask in one line with the entity name" in normalized
        or "please specify the item and the detail you need" in normalized
    )


def _prepend_repeat_context(response: str, repeat_count: int, session: dict) -> str:
    text = (response or "").strip()
    if repeat_count <= 0:
        return text

    if repeat_count == 1:
        return f"As mentioned earlier, {text}"

    # Third+ repeat: short answer + link to library/docs.
    compact = _trim_words(text, 80)
    link = _best_library_link(session)
    return f"As mentioned earlier, here is the short version:\n\n{compact}\n\nFor full details, see: {link}"


def _build_followup_suggestions(session: dict) -> list[str]:
    health_issue = session.get("health_issue") or {}
    condition_name = health_issue.get("name") or "this condition"
    product_name = session.get("last_mentioned_product")
    symptom_name = session.get("last_mentioned_symptom")
    remedy_name = session.get("last_mentioned_remedy") if ENABLE_REMEDY_FOLLOWUP else None

    suggestions = []
    if symptom_name:
        suggestions.append(f'Why is "{symptom_name}" happening?')
    if product_name:
        suggestions.append(f'How does "{product_name}" help?')
    if remedy_name:
        suggestions.append(f'How should I use "{remedy_name}"?')
    if not suggestions:
        suggestions = [
            f"How serious is {condition_name}?",
            "How long before I improve?",
            "When should I book a consultation?",
        ]
    return suggestions[:4]


def _append_suggested_followups(response: str, session: dict) -> str:
    if not response:
        return response
    lower = response.lower()
    if "you can ask next" in lower or "try one of these" in lower:
        return response

    suggestions = _build_followup_suggestions(session)
    suffix = "\n\nYou can ask next:\n" + "\n".join(f"• {q}" for q in suggestions[:3])
    return f"{response.rstrip()}{suffix}"


def _soft_close_message(session: dict, max_depth: int | None = None) -> str:
    link = _best_library_link(session)
    limit = int(max_depth or session.get("_followup_max_depth") or FOLLOWUP_MAX_DEPTH)
    return (
        f"We have completed {limit} follow-up questions in this session. "
        "For safety, please book a doctor consultation for further personalized advice.\n\n"
        f"Your condition summary is available here: {link}"
    )


def _repeat_count_for_question(session: dict, normalized_key: str) -> int:
    if not normalized_key:
        return 0
    repeat_map = session.get("followup_repeat_map") or {}
    direct = int(repeat_map.get(normalized_key, 0) or 0)
    if direct > 0:
        return direct

    # Similarity fallback for near-duplicate phrasing.
    best_similar = 0
    for key, count in (repeat_map or {}).items():
        if not key:
            continue
        if _jaccard(normalized_key, str(key)) >= 0.85:
            best_similar = max(best_similar, int(count or 0))
    return best_similar


def _record_followup_question(
    session: dict,
    user_message: str,
    normalized_key: str,
    intent: str,
    relevance: bool,
    action: str,
    route: str | None = None,
) -> None:
    now_iso = datetime.now(timezone.utc).isoformat()
    log_item = {
        "ts": now_iso,
        "question": (user_message or "").strip(),
        "normalized": normalized_key,
        "intent": intent,
        "relevant": bool(relevance),
        "action": action,
    }
    if route:
        log_item["route"] = route

    history = session.get("followup_question_log") or []
    history.append(log_item)
    if len(history) > FOLLOWUP_HISTORY_LIMIT:
        history = history[-FOLLOWUP_HISTORY_LIMIT:]
    session["followup_question_log"] = history

    repeat_map = session.get("followup_repeat_map") or {}
    if normalized_key:
        repeat_map[normalized_key] = int(repeat_map.get(normalized_key, 0) or 0) + 1
    # Bound unbounded growth
    if len(repeat_map) > FOLLOWUP_REPEAT_KEYS_LIMIT:
        trimmed = {}
        for item in history[-FOLLOWUP_REPEAT_KEYS_LIMIT:]:
            key = item.get("normalized")
            if key:
                trimmed[key] = int(repeat_map.get(key, 0) or 0)
        repeat_map = trimmed
    session["followup_repeat_map"] = repeat_map


def _should_force_regex_fallback(session: dict, message: str) -> bool:
    """
    Even when ALLOW_REGEX_FALLBACK is disabled globally, allow targeted fallback
    for clearly-specific user asks to preserve hybrid behavior.
    """
    normalized = _norm(message)
    if not normalized:
        return False

    is_specific_symptom_query = bool(_RE_SYMPTOM_QUERY_INTENT.search(message))
    is_timeline_query = bool(_RE_TIMELINE_INTENT.search(message))
    is_risk_query = bool(_RE_REDFLAG_INTENT.search(message)) if ENABLE_RED_FLAG_FOLLOWUP else False
    is_diet_med_query = bool(_RE_DIET_MEDICATION_QUERY.search(message))
    is_progression_query = bool(_RE_PROGRESSION_QUERY.search(message))
    is_specific_condition_why = bool(
        re.search(r"\b(why do i have|why i have|cause of|causes of|why this)\b", message, re.IGNORECASE)
    ) and bool(
        re.search(r"\b(condition|disease|health issue|diabetes|hypertension|gastritis)\b", message, re.IGNORECASE)
    )
    has_enough_tokens = len(normalized.split()) >= 3
    is_session_relevant = _is_relevant_to_session(session, message)

    return bool(
        has_enough_tokens
        and (
            is_specific_symptom_query
            or is_specific_condition_why
            or is_timeline_query
            or is_risk_query
            or is_diet_med_query
            or is_progression_query
            or is_session_relevant
        )
    )


def _build_symptom_summary_response(session: dict) -> str:
    health_issue = session.get("health_issue") or {}
    health_issue_name = health_issue.get("name", "your condition")
    confirmed = session.get("confirmed_symptoms") or []
    confirmed_names = [s.get("name") for s in confirmed if isinstance(s, dict) and s.get("name")]

    if confirmed_names:
        top = ", ".join(confirmed_names)
        return (
            f"For {health_issue_name}, the symptoms confirmed in this session are: {top}.\n\n"
            "If you want, I can explain each symptom and how it relates to your condition."
        )

    # Fallback: provide related symptoms from disease links if available.
    disease_id = health_issue.get("id")
    if disease_id:
        disease_links = _get_dataset("disease_symptoms")
        symptom_ids = [link.get("symptom_id") for link in disease_links if link.get("disease_id") == disease_id]
        symptoms = _get_dataset("symptoms")
        symptom_map = {s.get("id"): s.get("name") for s in symptoms if s.get("id")}
        related_names = [symptom_map[sid] for sid in symptom_ids if sid in symptom_map]
        related_names = [name for name in related_names if name]
        if related_names:
            top = ", ".join(list(dict.fromkeys(related_names))[:10])
            return (
                f"For {health_issue_name}, common related symptoms include: {top}.\n\n"
                "Tell me which one you feel right now and I will explain it in context."
            )

    return (
        "I don’t have confirmed symptom entries in this session yet. "
        "Tell me your current symptom and I’ll explain it in context."
    )


def _build_diet_medication_response(session: dict) -> str:
    health_issue = session.get("health_issue") or {}
    hi_name = health_issue.get("name", "this condition")
    hi_id = health_issue.get("id")
    hi_link = f"/health-issues/{hi_id}" if hi_id else "/library"
    return (
        f"For **{hi_name}**, diet control can significantly improve blood sugar and may reduce medication needs for some people, "
        "but it does not mean medication can be stopped automatically.\n\n"
        "Use your sugar readings and doctor follow-up to decide medication changes safely. "
        "Do not stop prescribed medicine on your own.\n\n"
        f"• [Condition profile]({hi_link})"
    )


def _build_progression_response(session: dict) -> str:
    health_issue = session.get("health_issue") or {}
    hi_name = health_issue.get("name", "this condition")
    return (
        f"Symptoms of **{hi_name}** can get worse over time if the condition stays uncontrolled. "
        "With consistent diet, medication adherence, sleep, activity, and monitoring, many people stabilize or improve.\n\n"
        "If symptoms suddenly worsen or new warning signs appear, seek medical care promptly."
    )

def _get_dataset(table: str) -> list[dict]:
    orchestrator = get_orchestrator()
    return orchestrator.get_dataset(table) or []


def _fetch_by_ids(table: str, ids: list[str]) -> list[dict]:
    if not ids:
        return []
    dataset = _get_dataset(table)
    wanted = set(ids)
    return [item for item in dataset if item.get("id") in wanted]


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _to_text_list(value: object) -> list[str]:
    if isinstance(value, (list, tuple)):
        return [_clean_text(item) for item in value if _clean_text(item)]
    text = _clean_text(value)
    return [text] if text else []


def _doctor_name(doctor: dict) -> str:
    return _clean_text(doctor.get("display_name")) or _clean_text(doctor.get("full_name")) or "Doctor"


def _doctor_sort_key(doctor: dict) -> tuple[int, int, int, str]:
    has_booking_rank = 0 if _clean_text(doctor.get("booking_url")) else 1
    featured_rank = 0 if bool(doctor.get("is_featured")) else 1
    try:
        sort_order = int(doctor.get("sort_order") or 0)
    except (TypeError, ValueError):
        sort_order = 0
    return has_booking_rank, featured_rank, sort_order, _doctor_name(doctor).lower()


def _doctor_department(doctor: dict, category_name_map: dict[str, str]) -> str | None:
    for category_id in _to_text_list(doctor.get("specialty_category_ids")):
        mapped = _clean_text(category_name_map.get(category_id))
        if mapped:
            return mapped
    return None


def _pick_consultation_doctor(session: dict) -> dict | None:
    health_issue = session.get("health_issue") or {}
    health_issue_id = _clean_text(health_issue.get("id"))

    doctors = _get_dataset("doctors")
    if not doctors:
        return None

    active_doctors: list[dict] = []
    for doctor in doctors:
        if not isinstance(doctor, dict):
            continue
        status = _clean_text(doctor.get("status")).lower()
        if status and status != "active":
            continue
        active_doctors.append(doctor)

    if not active_doctors:
        return None

    matched = [
        doctor
        for doctor in active_doctors
        if health_issue_id and health_issue_id in _to_text_list(doctor.get("health_issue_ids"))
    ]
    candidates = matched or active_doctors
    return sorted(candidates, key=_doctor_sort_key)[0]


def _build_consultation_response(session: dict) -> str:
    health_issue = session.get("health_issue") or {}
    health_issue_name = _clean_text(health_issue.get("name")) or "your condition"
    health_issue_id = _clean_text(health_issue.get("id"))
    condition_link = f"/health-issues/{health_issue_id}" if health_issue_id else "/library"

    doctor = _pick_consultation_doctor(session)
    if not doctor:
        return (
            f"For **{health_issue_name}**, a doctor consultation is recommended for personalized guidance.\n\n"
            "• [Browse available doctors](/doctors)\n"
            f"• [Condition profile]({condition_link})\n\n"
            "If symptoms become severe or sudden, seek urgent medical care."
        )

    category_name_map = {
        _clean_text(item.get("id")): _clean_text(item.get("name"))
        for item in _get_dataset("categories")
        if _clean_text(item.get("id"))
    }
    doctor_id = _clean_text(doctor.get("id"))
    doctor_name = _doctor_name(doctor)
    doctor_intro = _clean_text(doctor.get("bio"))
    doctor_booking_url = _clean_text(doctor.get("booking_url"))
    doctor_department = _doctor_department(doctor, category_name_map)

    blocks = [
        f"For **{health_issue_name}**, a consultation is recommended for personalized guidance.",
        f"Suggested doctor: **{doctor_name}**" + (f" ({doctor_department})" if doctor_department else "") + ".",
    ]
    if doctor_intro:
        blocks.append(_trim_words(doctor_intro, 28))

    links: list[str] = []
    if doctor_id:
        links.append(f"• [View doctor profile](/doctors/{doctor_id})")
    if doctor_booking_url:
        links.append(f"• [Book consultation]({doctor_booking_url})")
    else:
        links.append("• [Browse available doctors](/doctors)")
    links.append(f"• [Condition profile]({condition_link})")

    blocks.append("\n".join(links))
    blocks.append("If symptoms become severe or sudden, seek urgent medical care.")
    return "\n\n".join(blocks).strip()


def _pick_health_issue_video(session: dict) -> Optional[dict]:
    """Pick one published video linked to the active health issue, if available."""
    health_issue = session.get("health_issue") or {}
    health_issue_id = health_issue.get("id")
    if not health_issue_id:
        return None

    videos = _get_dataset("videos")
    if not videos:
        return None

    linked = []
    for video in videos:
        issue_ids = video.get("health_issue_ids") or []
        if isinstance(issue_ids, str):
            issue_ids = [issue_ids]
        if health_issue_id in issue_ids:
            linked.append(video)

    if not linked:
        return None

    published = [v for v in linked if (v.get("status") or "").lower() == "published"]
    pool = published or linked

    for video in pool:
        url = (video.get("source_url") or "").strip() or (video.get("embed_url") or "").strip()
        if url:
            return video
    return pool[0] if pool else None


def _health_issue_video_cta(session: dict) -> str:
    """Build a small educational video CTA line for follow-up responses."""
    video = _pick_health_issue_video(session)
    if not video:
        return ""

    health_issue = session.get("health_issue") or {}
    condition_name = (health_issue.get("name") or "this condition").strip()
    url = (video.get("source_url") or "").strip() or (video.get("embed_url") or "").strip()
    if not url:
        return ""

    title = (video.get("title") or video.get("name") or "Condition overview video").strip()
    return f"If you want more info on what {condition_name} is, watch this video: [{title}]({url})"


def _list_names(items: list[dict]) -> str:
    return ", ".join([i.get("name", "Unknown") for i in items]) if items else ""


def _token_overlap_score(query: str, name: str) -> int:
    q = set(_norm(query).split())
    n = set(_norm(name).split())
    return len(q & n)


def _find_best_item_by_name(user_text: str, items: list[dict]) -> Optional[dict]:
    """
    Try containment first, then token-overlap best match.
    """
    t = _norm(user_text)
    # direct containment
    for item in items:
        name = (item.get("name") or "").strip().lower()
        if name and name in t:
            return item

    # token overlap
    best = None
    best_score = 0
    for item in items:
        name = item.get("name") or ""
        score = _token_overlap_score(t, name)
        if score > best_score:
            best_score = score
            best = item

    # require at least 2 overlapping tokens to reduce false matches
    return best if best_score >= 2 else None


def _top_matches(user_text: str, items: list[dict], limit: int = 5) -> list[dict]:
    """
    Rank by token overlap score and return top items.
    """
    scored = []
    for item in items:
        name = item.get("name") or ""
        s = _token_overlap_score(user_text, name)
        if s > 0:
            scored.append((s, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [i for _, i in scored[:limit]]


def _extract_requested_fields(msg: str) -> set[str]:
    wants = set()
    if _RE_DOSAGE.search(msg):
        wants.add("dosage")
    if _RE_HOW_TO_TAKE.search(msg):
        wants.add("directions")
    if _RE_DURATION.search(msg):
        wants.add("duration")
    if _RE_WARNINGS.search(msg):
        wants.add("warnings")
    if _RE_INGREDIENTS.search(msg):
        wants.add("ingredients")
    if _RE_USES.search(msg):
        wants.add("uses")
    if _RE_INTERACTIONS.search(msg):
        wants.add("interactions")
    if _RE_ALTERNATIVES.search(msg):
        wants.add("alternatives")
    return wants


def _is_pronoun_product_recommendation_followup(message: str) -> bool:
    """
    Detect follow-up phrasing like:
    - "what product should I use for it"
    - "which one should I use"
    after prior symptom context.
    """
    normalized = _norm(message or "")
    if not normalized:
        return False

    asks_product = any(
        phrase in normalized
        for phrase in (
            "what product",
            "which product",
            "recommend product",
            "product should i use",
            "what should i use",
            "which one should i use",
            "what do i use",
            "which one do i use",
        )
    )
    if not asks_product:
        return False

    tokens = set(normalized.split())
    has_pronoun = bool({"it", "this", "that", "one"} & tokens)
    return has_pronoun


def _is_product_recommendation_question(message: str) -> bool:
    """Detect symptom/product recommendation requests."""
    return bool(_RE_PRODUCT_RECOMMENDATION_INTENT.search(message or ""))


def _get_disease_symptom_link(disease_id: str, symptom_id: str) -> Optional[dict]:
    """Get the disease-symptom relationship data including doc_hi_sym_text."""
    if not disease_id or not symptom_id:
        return None
    disease_symptoms = _get_dataset("disease_symptoms")
    for link in disease_symptoms:
        if link.get("disease_id") == disease_id and link.get("symptom_id") == symptom_id:
            return link
    return None


def _get_symptom_disease_relationship(session: dict, symptom_name: str) -> Optional[str]:
    """Get the documentation explaining why a symptom is linked to the health issue."""
    health_issue = session.get("health_issue") or {}
    disease_id = health_issue.get("id")
    if not disease_id:
        return None

    # Find the symptom by name
    symptoms = _get_dataset("symptoms")
    symptom = None
    symptom_name_lower = _norm(symptom_name)
    for s in symptoms:
        if _norm(s.get("name", "")) == symptom_name_lower:
            symptom = s
            break
        # Also check synonyms
        synonyms = s.get("synonyms") or []
        for syn in synonyms:
            if _norm(syn) == symptom_name_lower:
                symptom = s
                break
        if symptom:
            break

    if not symptom:
        return None

    link = _get_disease_symptom_link(disease_id, symptom.get("id"))
    if not link:
        return None

    # Return the documentation text
    return link.get("doc_hi_sym_text") or link.get("doc_hi_sym_html") or None


def _get_product_disease_relationship(session: dict, product_id: str) -> Optional[str]:
    """Get documentation explaining how a product helps with the health issue."""
    health_issue = session.get("health_issue") or {}
    baseline_product_docs = health_issue.get("baseline_product_docs") or []

    for doc in baseline_product_docs:
        if doc.get("product_id") == product_id:
            # Return the doc text or ingredient-level explanation
            doc_text = doc.get("doc_text") or doc.get("doc_html") or ""

            # Also include ingredient chunks if available
            ingredient_chunks = doc.get("ingredient_chunks") or []
            if ingredient_chunks:
                ingredient_details = []
                for chunk in ingredient_chunks:
                    ingredient = chunk.get("ingredient", "")
                    amount = chunk.get("amount", "")
                    chunk_text = chunk.get("doc_text") or chunk.get("doc_html") or ""
                    if ingredient and chunk_text:
                        ingredient_details.append(f"• {ingredient}{' (' + amount + ')' if amount else ''}: {chunk_text}")
                if ingredient_details:
                    doc_text += "\n\nIngredient benefits:\n" + "\n".join(ingredient_details)

            return doc_text if doc_text.strip() else None

    return None


def _format_relationship_answer(
    entity_type: str,
    entity_name: str,
    health_issue_name: str,
    relationship_doc: str,
    entity: dict
) -> str:
    """Format an answer explaining the relationship between entity and health issue."""
    parts = []

    if entity_type == "symptom":
        parts.append(f"**{entity_name}** and **{health_issue_name}**")
        # Include user's original description if available
        user_context = entity.get("user_context")
        if user_context:
            parts.append(f"\n*Your description: {user_context}*")
        if relationship_doc:
            parts.append(f"\n{relationship_doc}")
        else:
            overview = entity.get("overview", "")
            if overview:
                parts.append(f"\n{overview}")
            parts.append(f"\nThis symptom is commonly associated with {health_issue_name}.")
    elif entity_type == "product":
        parts.append(f"**{entity_name}** for **{health_issue_name}**")
        if relationship_doc:
            parts.append(f"\n{relationship_doc}")
        else:
            overview = entity.get("overview") or entity.get("description", "")
            if overview:
                parts.append(f"\n{overview}")
            parts.append(f"\nThis product is recommended as part of the baseline treatment for {health_issue_name}.")

    # Add link to entity
    entity_id = entity.get("id")
    if entity_id:
        if entity_type == "symptom":
            parts.append(f"\n• [View symptom profile](/symptoms/{entity_id})")
        elif entity_type == "product":
            parts.append(f"\n• [View product profile](/products/{entity_id})")

    return "\n".join(parts).strip()


def _get_any(item: dict, keys: Iterable[str]) -> str:
    for k in keys:
        v = item.get(k)
        if v:
            return v if isinstance(v, str) else str(v)
    return ""


def _format_item_details(item: dict, kind: str, requested: set[str], doc_snippet: str = "") -> str:
    """
    kind: "product" or "remedy"
    Uses flexible keys, so your DB can evolve without changing chatbot code.
    """
    name = item.get("name", "Unknown")

    # Key fallbacks (support different schemas)
    dosage = _get_any(item, ["recommended_dosage", "dosage", "dose"])
    directions = _get_any(item, ["directions", "how_to_use", "instructions"])
    duration = _get_any(item, ["duration_of_use", "duration"])
    uses = _get_any(item, ["uses", "indication", "benefits", "overview", "purpose"])
    ingredients = _get_any(item, ["ingredients", "composition", "active_ingredients", "active_ingredient"])
    interactions = _get_any(item, ["interactions", "drug_interactions"])
    # warnings is often a list
    warnings_val = item.get("warnings") or item.get("warning") or []
    if isinstance(warnings_val, list):
        warnings = "; ".join(warnings_val)
    else:
        warnings = str(warnings_val) if warnings_val else ""

    item_id = item.get("id")
    library_path = ""
    if item_id:
        if kind == "product":
            library_path = f"/products/{item_id}"
        elif kind == "remedy":
            library_path = f"/remedies/{item_id}"

    # If user didn't ask for specific fields -> show a compact “all we have”
    if not requested:
        parts = [f"Clinical details for {name} ({kind}):"]
        if uses:
            parts.append(f"• Uses: {uses}")
        if dosage:
            parts.append(f"• Dosage/Amount: {dosage}")
        if directions:
            parts.append(f"• Directions: {directions}")
        if duration:
            parts.append(f"• Duration: {duration}")
        if ingredients:
            parts.append(f"• Ingredients: {ingredients}")
        if interactions:
            parts.append(f"• Interactions: {interactions}")
        if warnings:
            parts.append(f"• Warnings: {warnings}")
        if doc_snippet:
            parts.append(f"• From documentation: {doc_snippet}")
        if library_path:
            parts.append(f"• Open in Library: [View profile]({library_path})")
        parts.append("\nIf you want, ask like: dosage?, warnings?, ingredients?, how to use?, how long?, etc.")
        return "\n".join(parts).strip()

    parts = [f"{name} ({kind})"]
    if "uses" in requested:
        parts.append(f"• Uses: {uses or 'Not available in database.'}")
    if "dosage" in requested:
        parts.append(f"• Dosage/Amount: {dosage or 'Not available in database.'}")
    if "directions" in requested:
        parts.append(f"• Directions: {directions or 'Not available in database.'}")
    if "duration" in requested:
        parts.append(f"• Duration: {duration or 'Not available in database.'}")
    if "ingredients" in requested:
        parts.append(f"• Ingredients: {ingredients or 'Not available in database.'}")
    if "interactions" in requested:
        parts.append(f"• Interactions: {interactions or 'Not available in database.'}")
    if "warnings" in requested:
        parts.append(f"• Warnings: {warnings or 'Not available in database.'}")
    if doc_snippet:
        parts.append(f"• From documentation: {doc_snippet}")
    if library_path:
        parts.append(f"\nOpen in Library: [View profile]({library_path})")
    # Safety note (generic, non-blocking)
    parts.append("\nNote: This is database information only. If you have medical conditions, take other medications, are pregnant, or symptoms are severe, consult a clinician.")
    return "\n".join(parts).strip()


def _build_disambiguation_response(
    products: list, remedies: list, symptoms: list, health_issue: dict
) -> FollowUpResult:
    """
    Build a response with clickable options when system is unsure what user is asking about.
    Shows available products, remedies, and symptoms with links.
    """
    lines = ["I'm not sure what you're asking about. Here are the items from your recommendations:\n"]

    # Products section
    if products:
        lines.append("**Products:**")
        for p in products[:4]:  # Limit to 4
            pid = p.get("id", "")
            name = p.get("name", "Unknown")
            link = f"/products/{pid}" if pid else ""
            if link:
                lines.append(f"• [{name}]({link}) — *\"How does {name} help?\"*")
            else:
                lines.append(f"• **{name}** — *\"How does {name} help?\"*")
        lines.append("")

    # Remedies section
    if remedies:
        lines.append("**Remedies:**")
        for r in remedies[:4]:
            rid = r.get("id", "")
            name = r.get("name", "Unknown")
            link = f"/remedies/{rid}" if rid else ""
            if link:
                lines.append(f"• [{name}]({link}) — *\"How do I use {name}?\"*")
            else:
                lines.append(f"• **{name}** — *\"How do I use {name}?\"*")
        lines.append("")

    # Symptoms section (if user confirmed any)
    if symptoms:
        lines.append("**Your symptoms:**")
        for s in symptoms[:4]:
            sid = s.get("id", "")
            name = s.get("name", "Unknown")
            link = f"/symptoms/{sid}" if sid else ""
            if link:
                lines.append(f"• [{name}]({link}) — *\"Why do I have {name}?\"*")
            else:
                lines.append(f"• **{name}** — *\"Why do I have {name}?\"*")
        lines.append("")

    # Condition link
    hi_id = health_issue.get("id", "")
    hi_name = health_issue.get("name", "your condition")
    if hi_id:
        lines.append(f"**Condition:** [{hi_name}](/health-issues/{hi_id}) — *\"Tell me about my condition\"*")

    lines.append("\nTry asking about a specific item, or click a link to view details.")

    return FollowUpResult(action="reply", bot_response="\n".join(lines))


def _handle_with_llm_router(session: dict, user_message: str) -> Optional[FollowUpResult]:
    """
    Use LLM-based routing to handle the follow-up question.
    Returns None if routing fails, allowing fallback to regex-based logic.
    """
    try:
        health_issue = session.get("health_issue") or {}
        confirmed_symptoms = session.get("confirmed_symptoms", [])

        # Get baseline products with full details including ingredients
        baseline_products = _fetch_by_ids("products", health_issue.get("baseline_product_ids", []))
        baseline_product_docs = health_issue.get("baseline_product_docs", [])

        # Build ingredient list from baseline products
        all_ingredients = []
        for doc in baseline_product_docs:
            product_id = doc.get("product_id")
            product_name = next((p.get("name") for p in baseline_products if p.get("id") == product_id), "")
            for chunk in doc.get("ingredient_chunks", []):
                ingredient_name = chunk.get("ingredient", "")
                if ingredient_name:
                    all_ingredients.append({
                        "name": ingredient_name,
                        "product_name": product_name,
                        "product_id": product_id
                    })

        # Build all related symptom names for current health issue (not only confirmed).
        related_symptom_names = []
        related_symptom_entities = []
        symptom_targeted_product_names = []
        disease_id = health_issue.get("id")
        if disease_id:
            disease_symptom_links = _get_dataset("disease_symptoms")
            symptom_ids = [link.get("symptom_id") for link in disease_symptom_links if link.get("disease_id") == disease_id]
            symptom_entities = _get_dataset("symptoms")
            symptom_map = {s.get("id"): s for s in symptom_entities}
            symptom_name_map = {sid: (symptom_map.get(sid) or {}).get("name") for sid in symptom_map.keys()}
            product_name_map = {p.get("id"): p.get("name") for p in _get_dataset("products")}
            related_symptom_names = list(dict.fromkeys([
                symptom_name_map[symptom_id]
                for symptom_id in symptom_ids
                if symptom_id and symptom_name_map.get(symptom_id)
            ]))
            related_symptom_entities = [
                symptom_map[symptom_id]
                for symptom_id in symptom_ids
                if symptom_id and symptom_map.get(symptom_id)
            ]
            for link in disease_symptom_links:
                if link.get("disease_id") != disease_id:
                    continue
                for chunk in link.get("doc_ingredient_chunks") or []:
                    product_name = product_name_map.get(chunk.get("product_id"))
                    if product_name:
                        symptom_targeted_product_names.append(product_name)

        # Build context for the router
        session_context = {
            "health_issue_name": health_issue.get("name", ""),
            "confirmed_symptom_names": [s.get("name") for s in confirmed_symptoms if s.get("name")],
            "related_symptom_names": related_symptom_names,
            "baseline_product_names": [p.get("name") for p in baseline_products],
            "symptom_targeted_product_names": list(dict.fromkeys(symptom_targeted_product_names)),
            "baseline_remedy_names": (
                [r.get("name") for r in _fetch_by_ids("remedies", health_issue.get("baseline_remedy_ids", []))]
                if ENABLE_REMEDY_FOLLOWUP
                else []
            ),
            "ingredient_names": [i.get("name") for i in all_ingredients],
            "ingredients": all_ingredients,
            "last_mentioned_product": session.get("last_mentioned_product"),
            "last_mentioned_ingredient": session.get("last_mentioned_ingredient"),
            "last_mentioned_remedy": session.get("last_mentioned_remedy") if ENABLE_REMEDY_FOLLOWUP else None,
            "last_mentioned_symptom": session.get("last_mentioned_symptom"),
            "last_mentioned_focus": session.get("last_mentioned_focus"),
        }

        # Enrich with full document content from pre-loaded followup context
        followup_ctx = session.get("followup_context") or {}
        if followup_ctx:
            session_context["health_issue_overview"] = (followup_ctx.get("health_issue") or {}).get("basic_overview", "")
            session_context["health_issue_detailed"] = (followup_ctx.get("health_issue") or {}).get("detailed_overview", "")
            session_context["baseline_product_docs"] = followup_ctx.get("baseline_products", [])
            session_context["symptom_contexts"] = followup_ctx.get("symptom_contexts", [])
            session_context["baseline_remedy_docs"] = (
                followup_ctx.get("baseline_remedies", []) if ENABLE_REMEDY_FOLLOWUP else []
            )

            symptom_targeted_names: list[str] = []
            for symptom_ctx in followup_ctx.get("symptom_contexts") or []:
                rels = (
                    symptom_ctx.get("symptom_product_relationships")
                    or symptom_ctx.get("hi_symptom_product_relationships")
                    or symptom_ctx.get("direct_symptom_product_relationships")
                    or []
                )
                for rel in rels:
                    product_name = (rel.get("product_name") or "").strip()
                    if product_name:
                        symptom_targeted_names.append(product_name)
            session_context["symptom_targeted_product_names"] = list(dict.fromkeys(symptom_targeted_names))

        # Step 1: Route the question
        routing_result = route_question(user_message, session_context)
        route = routing_result.get("route", "unknown")
        params = routing_result.get("params", {})
        confidence = routing_result.get("confidence", "low")
        session["followup_last_route"] = route

        if not ENABLE_REMEDY_FOLLOWUP and route in REMEDY_ROUTES:
            return FollowUpResult(
                action="reply",
                bot_response=(
                    "Remedy follow-up is currently disabled in this environment. "
                    "Please ask about your condition, symptoms, products, or foods."
                ),
            )
        if not ENABLE_RED_FLAG_FOLLOWUP and route in RED_FLAG_ROUTES:
            return FollowUpResult(
                action="reply",
                bot_response=(
                    "Red-flag follow-up is currently disabled in this environment. "
                    "Please ask about your condition, symptoms, products, remedies, or foods."
                ),
            )

        # Continuity guard:
        # If user asks "what product should I use for it" after symptom discussion,
        # force symptom->product route using last mentioned symptom.
        last_symptom = session_context.get("last_mentioned_symptom") or session.get("last_mentioned_symptom")
        if (
            last_symptom
            and _is_pronoun_product_recommendation_followup(user_message)
            and route in {"unknown", "baseline_products", "hi_product_formulation", "health_issue_overview"}
        ):
            route = "symptom_product_direct"
            params = {
                "product_name": "baseline product",
                "symptom_name": last_symptom,
                "include_disease_context": True,
            }
            confidence = "high"

        # Symptom recommendation guard:
        # If user asks what product is recommended for a specific symptom and does not
        # explicitly mention a product name, force HI<->Symptom_Rec_Products routing.
        mentioned_symptom = None
        symptom_mentions = find_entity_mentions(
            user_message,
            related_symptom_entities,
            name_keys=("name",),
            alias_keys=("synonyms", "patient_phrases"),
        ) if related_symptom_entities else []
        if symptom_mentions:
            mentioned_symptom = symptom_mentions[0].get("name")
        elif (
            session_context.get("last_mentioned_symptom")
            and re.search(r"\b(this symptom|that symptom|the symptom|for it)\b", user_message, re.IGNORECASE)
        ):
            mentioned_symptom = session_context.get("last_mentioned_symptom")

        explicit_product = _find_best_item_by_name(user_message, _get_dataset("products"))
        asks_recommendation = _is_product_recommendation_question(user_message)
        if asks_recommendation and mentioned_symptom and not explicit_product:
            route = "hi_symptom_rec_products"
            params = {
                "product_name": "baseline product",
                "symptom_name": mentioned_symptom,
                "include_disease_context": bool(params.get("include_disease_context")),
                "response_depth": params.get("response_depth", "normal"),
            }
            confidence = "high"
        elif route in {"symptom_product_direct", "hi_symptom_rec_products", "product_symptom_relationship"}:
            if mentioned_symptom and not params.get("symptom_name"):
                params["symptom_name"] = mentioned_symptom
            if mentioned_symptom and not explicit_product and params.get("product_name") not in {
                None,
                "",
                "baseline product",
                "the product",
                "recommended product",
            }:
                # Prevent hallucinated baseline product picks for symptom-specific asks.
                params["product_name"] = "baseline product"

        # Product-context continuation guard:
        # warning/side-effect/time/duration asks should prefer the last product focus.
        last_product_name = session_context.get("last_mentioned_product") or session.get("last_mentioned_product")
        if last_product_name and _RE_WARNINGS.search(user_message) and route in {"red_flags", "unknown", "health_issue_overview"}:
            route = "product_details"
            params = {"product_name": last_product_name, "fields": ["warnings", "side_effects"]}
            confidence = "high"
        elif last_product_name and _RE_PRODUCT_CONTEXT_FOLLOWUP.search(user_message) and route in {
            "unknown",
            "health_issue_overview",
            "red_flags",
        }:
            route = "product_details"
            params = {"product_name": last_product_name}
            confidence = "high"

        logger.info(f"LLM Router: route={route}, params={params}, confidence={confidence}")

        # Handle reset action
        if route == "reset_session":
            return FollowUpResult(action="reset", bot_response="Okay — I've reset this chat. Tell me what symptoms you're experiencing.")

        # If confidence is low or unknown route, let fallback handle it
        if route == "unknown" or confidence == "low":
            logger.info("LLM Router: low confidence or unknown route, falling back to regex")
            return None

        # Step 2: Fetch data for the route
        data = fetch_route_data(route, params, session)

        if not data.get("success"):
            logger.warning(f"LLM Router: fetch failed - {data.get('error')}")
            return None

        # If symptom->product route also asks disease context, explicitly hydrate HI->Product continuation.
        if route in {"symptom_product_direct", "hi_symptom_rec_products", "product_symptom_relationship"}:
            asks_condition_context = bool(params.get("include_disease_context"))
            msg_lower = (user_message or "").lower()
            if (
                asks_condition_context
                or "diabetes" in msg_lower
                or "condition" in msg_lower
                or "disease" in msg_lower
                or "cure" in msg_lower
            ):
                product_name = (params.get("product_name") or (data.get("data", {}) or {}).get("product_name") or "").strip()
                if product_name:
                    continuation = fetch_route_data(
                        "hi_product_formulation",
                        {"product_name": product_name, "response_depth": params.get("response_depth")},
                        session,
                    )
                    if continuation.get("success"):
                        continuation_data = continuation.get("data", {})
                        route_data = data.get("data", {})
                        if route_data is not None:
                            if not route_data.get("general_relationship"):
                                route_data["general_relationship"] = continuation_data.get("relationship_doc")
                            if not route_data.get("hi_product_ingredient_docs"):
                                route_data["hi_product_ingredient_docs"] = continuation_data.get("ingredient_benefits", [])
                            data["data"] = route_data

        session_context["current_route"] = route
        session_context["current_route_params"] = params

        # Step 3: Format the response
        response = format_response(route, data, user_message, session_context)
        video_cta = _health_issue_video_cta(session)
        if video_cta and video_cta not in response:
            response = f"{response}\n\n{video_cta}"

        # Track mentioned entities for context in next turn
        route_data = data.get("data", {})
        if route_data.get("product_name"):
            session["last_mentioned_product"] = route_data.get("product_name")
            session["last_mentioned_focus"] = "product"
        if route_data.get("ingredient_name"):
            session["last_mentioned_ingredient"] = route_data.get("ingredient_name")
        if ENABLE_REMEDY_FOLLOWUP and route_data.get("remedy_name"):
            session["last_mentioned_remedy"] = route_data.get("remedy_name")
            session["last_mentioned_focus"] = "remedy"
        if route_data.get("symptom_name"):
            session["last_mentioned_symptom"] = route_data.get("symptom_name")

        return FollowUpResult(action="reply", bot_response=response)

    except Exception as e:
        logger.error(f"LLM Router error: {e}")
        return None


def _handle_follow_up_question_core(session: dict, user_message: str, symptom_service=None) -> FollowUpResult:
    msg = user_message or ""

    # Quick reset check (doesn't need LLM)
    if _RE_RESET_INTENT.search(msg):
        return FollowUpResult(action="reset", bot_response="Okay — I've reset this chat. Tell me what symptoms you're experiencing.")

    # Deterministic high-value intents to avoid routing drift.
    if _RE_DIET_MEDICATION_QUERY.search(msg):
        return FollowUpResult(action="reply", bot_response=_build_diet_medication_response(session))
    if _RE_PROGRESSION_QUERY.search(msg):
        return FollowUpResult(action="reply", bot_response=_build_progression_response(session))

    # Try LLM-based routing first (if enabled)
    if USE_LLM_ROUTER:
        llm_result = _handle_with_llm_router(session, msg)
        if llm_result:
            return llm_result
        if not ALLOW_REGEX_FALLBACK:
            if _should_force_regex_fallback(session, msg):
                logger.info("LLM Router returned None; forcing regex fallback for a specific follow-up ask")
            else:
                return FollowUpResult(
                    action="reply",
                    bot_response=(
                        "I couldn't map that follow-up clearly. "
                        "Please ask in one line with the entity name "
                        f"({'symptom/product/remedy/food' if ENABLE_REMEDY_FOLLOWUP else 'symptom/product/food'}) "
                        "and what you need."
                    ),
                )
        else:
            logger.info("LLM Router returned None, falling back to regex-based routing")

    health_issue = session.get("health_issue") or {}
    health_issue_name = health_issue.get("name", "your condition")
    product_ids = health_issue.get("baseline_product_ids", []) or []
    remedy_ids = (health_issue.get("baseline_remedy_ids", []) or []) if ENABLE_REMEDY_FOLLOWUP else []
    red_flag_ids = (health_issue.get("red_flag_ids", []) or []) if ENABLE_RED_FLAG_FOLLOWUP else []
    confirmed_symptoms = session.get("confirmed_symptoms", [])

    # Recommended items (if present)
    rec_products = _fetch_by_ids("products", product_ids) if product_ids else []
    rec_remedies = _fetch_by_ids("remedies", remedy_ids) if remedy_ids else []
    red_flags = _fetch_by_ids("red_flags", red_flag_ids) if red_flag_ids else []

    # Full datasets (so user can ask ANY product/remedy/food)
    all_products = _get_dataset("products")
    all_remedies = _get_dataset("remedies") if ENABLE_REMEDY_FOLLOWUP else []
    all_foods = _get_dataset("foods")

    # -----------------------
    # Handle relative references first (baseline product, the condition, etc.)
    # -----------------------
    is_baseline_product_ref = bool(_RE_BASELINE_PRODUCT.search(msg))
    is_baseline_remedy_ref = bool(_RE_BASELINE_REMEDY.search(msg)) if ENABLE_REMEDY_FOLLOWUP else False
    is_condition_ref = bool(_RE_THE_CONDITION.search(msg))
    is_relationship_query = bool(_RE_RELATIONSHIP_QUERY.search(msg))

    # Initialize chosen items
    chosen_product = None
    chosen_remedy = None
    chosen_food = None

    # If user asks about "baseline product" or "the product", resolve to actual products
    if is_baseline_product_ref and rec_products:
        # User is asking about the baseline product(s)
        if len(rec_products) == 1:
            chosen_product = rec_products[0]
        else:
            # Multiple baseline products - check if asking about relationship or general info
            if is_relationship_query:
                # Show how all baseline products help with the condition
                parts = [f"**Baseline products for {health_issue_name}:**\n"]
                for product in rec_products:
                    product_name = product.get("name", "Unknown")
                    relationship_doc = _get_product_disease_relationship(session, product.get("id"))
                    if relationship_doc:
                        parts.append(f"**{product_name}:**\n{relationship_doc}\n")
                    else:
                        overview = product.get("overview") or product.get("description", "")
                        parts.append(f"**{product_name}:** {overview or 'Recommended for this condition.'}\n")
                return FollowUpResult(action="reply", bot_response="\n".join(parts).strip())
            else:
                # List baseline products for selection
                product_names = [f"• {p.get('name', 'Unknown')}" for p in rec_products]
                return FollowUpResult(
                    action="reply",
                    bot_response=f"The baseline products for {health_issue_name} are:\n\n" + "\n".join(product_names) +
                    "\n\nAsk about a specific product for more details."
                )

    # If user asks about "baseline remedy" or "the remedy", resolve to actual remedies
    if is_baseline_remedy_ref and rec_remedies:
        if len(rec_remedies) == 1:
            chosen_remedy = rec_remedies[0]
        else:
            remedy_names = [f"• {r.get('name', 'Unknown')}" for r in rec_remedies]
            return FollowUpResult(
                action="reply",
                bot_response=f"The baseline remedies for {health_issue_name} are:\n\n" + "\n".join(remedy_names) +
                "\n\nAsk about a specific remedy for more details."
            )

    # Find chosen items by name matching (if not already resolved from baseline references)
    if not chosen_product:
        chosen_product = _find_best_item_by_name(msg, rec_products) or _find_best_item_by_name(msg, all_products)
    # Pronoun/product-context follow-up: reuse previous product focus.
    if not chosen_product and _RE_PRODUCT_CONTEXT_FOLLOWUP.search(msg):
        last_product_name = session.get("last_mentioned_product")
        if last_product_name:
            chosen_product = _find_best_item_by_name(str(last_product_name), rec_products) or _find_best_item_by_name(
                str(last_product_name), all_products
            )
    if ENABLE_REMEDY_FOLLOWUP and not chosen_remedy:
        chosen_remedy = _find_best_item_by_name(msg, rec_remedies) or _find_best_item_by_name(msg, all_remedies)
    chosen_food = _find_best_item_by_name(msg, all_foods) if all_foods else None

    # -----------------------
    # Handle relationship queries (why is X linked to Y, how does X work with Y)
    # -----------------------
    if is_relationship_query:
        # Check if asking about a symptom relationship
        for symptom in confirmed_symptoms:
            symptom_name = symptom.get("name", "")
            if symptom_name and _norm(symptom_name) in _norm(msg):
                relationship_doc = _get_symptom_disease_relationship(session, symptom_name)
                return FollowUpResult(
                    action="reply",
                    bot_response=_format_relationship_answer(
                        "symptom", symptom_name, health_issue_name, relationship_doc, symptom
                    )
                )

        # Check if asking about a product relationship
        if chosen_product:
            product_name = chosen_product.get("name", "")
            relationship_doc = _get_product_disease_relationship(session, chosen_product.get("id"))
            return FollowUpResult(
                action="reply",
                bot_response=_format_relationship_answer(
                    "product", product_name, health_issue_name, relationship_doc, chosen_product
                )
            )

        # Check all symptoms dataset for relationship queries
        all_symptoms = _get_dataset("symptoms")
        for symptom in all_symptoms:
            symptom_name = symptom.get("name", "")
            if symptom_name and _norm(symptom_name) in _norm(msg):
                relationship_doc = _get_symptom_disease_relationship(session, symptom_name)
                return FollowUpResult(
                    action="reply",
                    bot_response=_format_relationship_answer(
                        "symptom", symptom_name, health_issue_name, relationship_doc, symptom
                    )
                )

    # If user asks about "the condition" or "this condition"
    if is_condition_ref and health_issue:
        hi_name = health_issue.get("name", "your condition")
        overview = health_issue.get("overview", "")
        condition_id = health_issue.get("id")
        condition_link = f"/health-issues/{condition_id}" if condition_id else ""

        doc_snippet = get_doc_snippet(health_issue, msg)
        resp = f"**{hi_name}**\n\n"
        if overview:
            resp += f"{overview}\n"
        if doc_snippet:
            resp += f"\nFrom documentation: {doc_snippet}\n"
        if condition_link:
            resp += f"\n• [View condition profile]({condition_link})"
        return FollowUpResult(action="reply", bot_response=resp.strip())

    # Keyword intents
    is_product = bool(_RE_PRODUCT_INTENT.search(msg)) or bool(chosen_product)
    is_remedy = (bool(_RE_REMEDY_INTENT.search(msg)) or bool(chosen_remedy)) if ENABLE_REMEDY_FOLLOWUP else False
    is_food = bool(_RE_FOOD_INTENT.search(msg)) or bool(chosen_food)
    is_consultation_query = bool(_RE_CONSULTATION_INTENT.search(msg))
    is_redflag = bool(_RE_REDFLAG_INTENT.search(msg)) if ENABLE_RED_FLAG_FOLLOWUP else False
    is_timeline_query = bool(_RE_TIMELINE_INTENT.search(msg))
    is_symptom_query = bool(_RE_SYMPTOM_QUERY_INTENT.search(msg))
    is_explain = bool(_RE_EXPLAIN_INTENT.search(msg))
    looks_like_symptoms = bool(_RE_SYMPTOM_LIKE.search(msg))

    # Symptom summary request (hybrid freeform support).
    if is_symptom_query and not (is_product or is_remedy or is_food):
        return FollowUpResult(action="reply", bot_response=_build_symptom_summary_response(session))

    is_condition_why_query = bool(
        re.search(r"\b(why do i have|why i have|cause of|causes of|why this)\b", msg, re.IGNORECASE)
    ) and bool(
        re.search(r"\b(condition|disease|health issue|diabetes|hypertension|gastritis)\b", msg, re.IGNORECASE)
        or (health_issue.get("name") and _norm(health_issue.get("name")) in _norm(msg))
    )
    if is_condition_why_query and health_issue:
        hi_name = health_issue.get("name", "your condition")
        why_text = (
            health_issue.get("why_do_i_have_text")
            or health_issue.get("why_do_i_have_html")
            or health_issue.get("overview")
            or ""
        )
        condition_id = health_issue.get("id")
        condition_link = f"/health-issues/{condition_id}" if condition_id else ""
        response = f"Why you may have **{hi_name}**:\n\n{why_text or 'This can happen due to multiple factors including lifestyle, genetics, and metabolic changes.'}"
        if condition_link:
            response += f"\n\n• [View condition profile]({condition_link})"
        return FollowUpResult(action="reply", bot_response=response.strip())

    if is_timeline_query and not (is_product or is_remedy or is_food):
        hi_name = health_issue.get("name", "your condition")
        timeline_text = (
            health_issue.get("expected_timeline_text")
            or health_issue.get("timeline_text")
            or health_issue.get("recovery_timeline_text")
            or ""
        )
        if timeline_text:
            response = f"Expected improvement timeline for **{hi_name}**:\n\n{timeline_text}"
        else:
            response = (
                f"For **{hi_name}**, improvement is usually gradual over days to weeks when recommendations are followed consistently. "
                "If symptoms worsen, persist, or new warning signs appear, please seek medical care."
            )
        return FollowUpResult(action="reply", bot_response=response.strip())

    if is_consultation_query and not (is_product or is_remedy or is_food):
        return FollowUpResult(action="reply", bot_response=_build_consultation_response(session))

    # If user is clearly describing symptoms, restart the symptom flow
    if looks_like_symptoms and not (is_product or is_remedy or is_food or is_redflag or is_explain or is_consultation_query):
        return FollowUpResult(action="restart_flow")

    # If nothing matched, don’t restart automatically — guide the user
    if not (is_product or is_remedy or is_food or is_redflag or is_explain or is_timeline_query or is_consultation_query):
        # Try to answer from recommended/linked items in session
        recommendation_service = get_recommendation_service()
        confirmed_symptoms = session.get("confirmed_symptoms", [])
        confirmed_symptom_ids = [s.get("id") for s in confirmed_symptoms if s.get("id")]

        linked_products = recommendation_service.get_symptom_products(confirmed_symptom_ids)
        linked_remedies = recommendation_service.get_symptom_remedies(confirmed_symptom_ids) if ENABLE_REMEDY_FOLLOWUP else []
        foods_include, foods_avoid = recommendation_service.get_foods_for_health_issue(health_issue.get("id"))
        symptom_foods_include, symptom_foods_avoid = recommendation_service.get_symptom_foods(confirmed_symptom_ids)

        recommended_products = rec_products + linked_products
        recommended_remedies = rec_remedies + linked_remedies
        recommended_foods = foods_include + foods_avoid + symptom_foods_include + symptom_foods_avoid

        matched = []
        for entity_type, items in (("products", recommended_products), ("foods", recommended_foods), ("symptoms", confirmed_symptoms)):
            matches = find_entity_mentions(msg, items)
            for item in matches[:2]:
                matched.append(build_simple_entity_answer(entity_type, item, msg))
        if ENABLE_REMEDY_FOLLOWUP:
            remedy_matches = find_entity_mentions(msg, recommended_remedies)
            for item in remedy_matches[:2]:
                matched.append(build_simple_entity_answer("remedies", item, msg))

        if matched:
            return FollowUpResult(action="reply", bot_response="\n\n".join(matched))

        # Show clickable options when system is unsure
        return _build_disambiguation_response(rec_products, rec_remedies, confirmed_symptoms, health_issue)

    # -----------------------
    # EXPLAIN/RECAP
    # -----------------------
    if is_explain:
        hi_name = health_issue.get("name", "your condition")
        overview = health_issue.get("overview", "")
        condition_id = health_issue.get("id")
        condition_link = f"/health-issues/{condition_id}" if condition_id else ""
        p_names = _list_names(rec_products)
        r_names = _list_names(rec_remedies)

        doc_snippet = get_doc_snippet(health_issue, msg)
        resp = f"Clinical recap for {hi_name}:\n\n"
        if condition_link:
            resp += f"• Condition profile: [View in Library]({condition_link})\n"
        if overview:
            resp += f"About: {overview}\n"
        if doc_snippet:
            resp += f"From documentation: {doc_snippet}\n"
        if p_names:
            resp += f"Suggested products: {p_names}\n"
        if r_names:
            resp += f"Home remedies: {r_names}\n"
        if ENABLE_RED_FLAG_FOLLOWUP and red_flags:
            resp += "\nYou can also ask: when should I see a doctor?"
        return FollowUpResult(action="reply", bot_response=resp.strip())

    # -----------------------
    # RED FLAGS
    # -----------------------
    if ENABLE_RED_FLAG_FOLLOWUP and is_redflag:
        if not red_flags:
            return FollowUpResult(
                action="reply",
                bot_response=(
                "No red-flag details are saved for this recommendation.\n\n"
                "If symptoms worsen suddenly, become severe, or you’re worried, please seek medical care."
                ),
            )

        lines = []
        for rf in red_flags:
            urgency = rf.get("urgency", "urgent")
            name = rf.get("name", "Warning sign")
            msg_text = rf.get("message", "")
            lines.append(f"• {name} ({urgency}): {msg_text}")

            return FollowUpResult(action="reply", bot_response="Warning signs to monitor:\n\n" + "\n".join(lines))

    # -----------------------
    # PRODUCT Qs (global)
    # -----------------------
    if is_product:
        if not all_products:
            return FollowUpResult(action="reply", bot_response="No product records are available in the database right now.")

        chosen = chosen_product
        if not chosen:
            matches = _top_matches(msg, all_products, limit=6)
            if matches:
                return FollowUpResult(
                    action="reply",
                    bot_response="Which product do you mean?\n\n"
                    + "\n".join([f"• {p.get('name','Unknown')}" for p in matches]),
                )
            return FollowUpResult(action="reply", bot_response="I couldn’t find that product in the database. Please provide the exact name.")

        requested = _extract_requested_fields(msg)
        doc_snippet = get_doc_snippet(chosen, msg)
        return FollowUpResult(
            action="reply",
            bot_response=_format_item_details(chosen, "product", requested, doc_snippet=doc_snippet),
        )

    # -----------------------
    # REMEDY Qs (global)
    # -----------------------
    if is_remedy:
        if not all_remedies:
            return FollowUpResult(action="reply", bot_response="No home remedy records are available in the database right now.")

        chosen = chosen_remedy
        if not chosen:
            matches = _top_matches(msg, all_remedies, limit=6)
            if matches:
                return FollowUpResult(
                    action="reply",
                    bot_response="Which remedy do you mean?\n\n"
                    + "\n".join([f"• {r.get('name','Unknown')}" for r in matches]),
                )
            return FollowUpResult(action="reply", bot_response="I couldn’t find that remedy in the database. Please provide the exact name.")

        requested = _extract_requested_fields(msg)
        doc_snippet = get_doc_snippet(chosen, msg)
        return FollowUpResult(
            action="reply",
            bot_response=_format_item_details(chosen, "remedy", requested, doc_snippet=doc_snippet),
        )

    # -----------------------
    # FOOD Qs (global)
    # -----------------------
    if is_food:
        if not all_foods:
            return FollowUpResult(action="reply", bot_response="No food records are available in the database right now.")

        chosen = chosen_food
        if not chosen:
            matches = _top_matches(msg, all_foods, limit=6)
            if matches:
                return FollowUpResult(
                    action="reply",
                    bot_response="Which food do you mean?\n\n"
                    + "\n".join([f"• {f.get('name','Unknown')}" for f in matches]),
                )
            return FollowUpResult(action="reply", bot_response="I couldn’t find that food in the database. Please provide the exact name.")

        return FollowUpResult(
            action="reply",
            bot_response=build_simple_entity_answer("foods", chosen, msg),
        )

    # Fall back: try to answer from any entity documentation mentioned in the message
    datasets = {
        "health_issues": _get_dataset("health_issues"),
        "symptoms": _get_dataset("symptoms"),
        "products": _get_dataset("products"),
        "foods": _get_dataset("foods"),
    }
    if ENABLE_REMEDY_FOLLOWUP:
        datasets["remedies"] = _get_dataset("remedies")
    if ENABLE_RED_FLAG_FOLLOWUP:
        datasets["red_flags"] = _get_dataset("red_flags")

    matched_answers = []
    for entity_type, items in datasets.items():
        matches = find_entity_mentions(msg, items)
        for item in matches[:2]:
            matched_answers.append(build_simple_entity_answer(entity_type, item, msg))

    if matched_answers:
        return FollowUpResult(action="reply", bot_response="\n\n".join(matched_answers))

    return FollowUpResult(
        action="reply",
        bot_response="Please specify the item and the detail you need (dosage, warnings, ingredients, duration, etc.).",
    )


def handle_follow_up_question(session: dict, user_message: str, symptom_service=None) -> FollowUpResult:
    """
    Public entrypoint with safety wrappers:
    - follow-up depth limiting
    - repeated-question handling
    - clarifying fallback for vague queries
    - response length control (token/cost guardrail)
    """
    msg = (user_message or "").strip()
    _ensure_followup_state(session)
    policy = get_followup_policy()
    max_depth = max(1, int(policy.get("max_depth", FOLLOWUP_MAX_DEPTH)))
    soft_word_limit = max(120, min(int(policy.get("target_word_limit", FOLLOWUP_WORD_SOFT_LIMIT)), 350))
    hard_word_limit = max(soft_word_limit, min(int(policy.get("hard_word_limit", FOLLOWUP_WORD_HARD_LIMIT)), 350))
    enable_clarifying_fallback = bool(policy.get("enable_clarifying_fallback", True))
    enable_repeat_escalation = bool(policy.get("enable_repeat_escalation", True))
    enable_suggestions = bool(policy.get("enable_suggestions", True))
    session["_followup_max_depth"] = max_depth

    # Reset keeps behavior explicit and clears follow-up counters.
    if _RE_RESET_INTENT.search(msg):
        session["followup_turn_count"] = 0
        session["followup_closed"] = False
        session["followup_last_intent"] = None
        session["followup_last_route"] = None
        session["followup_question_log"] = []
        session["followup_repeat_map"] = {}
        return FollowUpResult(
            action="reset",
            bot_response="Okay — I've reset this chat. Tell me what symptoms you're experiencing.",
        )

    if bool(session.get("followup_closed")):
        return FollowUpResult(action="reply", bot_response=_soft_close_message(session, max_depth=max_depth))

    turn_count = int(session.get("followup_turn_count") or 0)
    if turn_count >= max_depth:
        session["followup_closed"] = True
        return FollowUpResult(action="reply", bot_response=_soft_close_message(session, max_depth=max_depth))

    normalized_key = _normalize_repeat_key(msg)
    repeat_count = _repeat_count_for_question(session, normalized_key)
    intent = _classify_followup_intent(msg)
    relevance = _is_relevant_to_session(session, msg)
    session["followup_last_intent"] = intent

    if enable_clarifying_fallback and _looks_vague_followup(msg, session):
        result = FollowUpResult(action="reply", bot_response=_build_clarifying_followup_prompt(session))
        _record_followup_question(
            session=session,
            user_message=msg,
            normalized_key=normalized_key,
            intent=intent,
            relevance=relevance,
            action=result.action,
            route="clarify_vague",
        )
    else:
        result = _handle_follow_up_question_core(session, msg, symptom_service=symptom_service)
        if enable_clarifying_fallback and result.action == "reply" and _is_generic_router_fallback(result.bot_response or ""):
            result = FollowUpResult(action="reply", bot_response=_build_clarifying_followup_prompt(session))
        _record_followup_question(
            session=session,
            user_message=msg,
            normalized_key=normalized_key,
            intent=intent,
            relevance=relevance,
            action=result.action,
        )

    if result.action != "reply":
        return result

    response_text = (result.bot_response or "").strip()
    if enable_repeat_escalation:
        response_text = _prepend_repeat_context(response_text, repeat_count, session)

    followup_suggestions: list[str] = []
    if enable_suggestions:
        followup_suggestions = _build_followup_suggestions(session)

    # Word control for cost and readability
    if _word_count(response_text) > soft_word_limit:
        response_text = _trim_words(response_text, soft_word_limit)
    if _word_count(response_text) > hard_word_limit:
        response_text = _trim_words(response_text, hard_word_limit)

    turn_count += 1
    session["followup_turn_count"] = turn_count
    if turn_count >= max_depth:
        session["followup_closed"] = True
        followup_suggestions = []
        close_line = (
            "\n\nWe’re done with follow-up for this session. "
            "Please book a consultation for further personalized guidance."
        )
        response_text = _trim_words(f"{response_text}{close_line}", hard_word_limit)

    result.bot_response = response_text
    result.followup_suggestions = followup_suggestions
    return result
