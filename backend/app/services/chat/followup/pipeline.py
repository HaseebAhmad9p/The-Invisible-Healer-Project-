# backend/app/services/chat/followup_pipeline.py
"""
Follow-Up Pipeline System.

A strict 4-stage pipeline for handling follow-up questions:
1) RESOLVE: Entity name matching (deterministic)
2) PLAN: Route selection with budget (LLM router)
3) EXECUTE: Fetch data with blocks + citations (LLM executor)
4) COMPOSE: Final interactive answer (LLM composer)

Key Principles:
- Every answer MUST have citations (at least one per section/block)
- Route budget prevents information dumps (max 2 normal, max 4 deep)
- Dosage ONLY comes from backend, never LLM-generated
- Blocks + citations format enforced on all route outputs
"""

from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from openai import OpenAI

from ....core.blocking_io import run_guarded_llm_call
from ....core.config import get_settings
from ....orchestrator import get_orchestrator
from ..llm_router.routes import AVAILABLE_ROUTES, normalize_route_name

load_dotenv(Path(__file__).resolve().parents[4] / ".env")
logger = logging.getLogger(__name__)

_settings = get_settings()
OPENAI_API_KEY = (_settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY") or "").strip()
if OPENAI_API_KEY:
    os.environ.setdefault("OPENAI_API_KEY", OPENAI_API_KEY)

client = OpenAI(api_key=OPENAI_API_KEY, timeout=15.0) if OPENAI_API_KEY else None
LLM_MODEL = os.getenv("LLM_MODEL", _settings.LLM_MODEL or "gpt-4o-mini")


def _create_chat_completion(**kwargs: Any) -> Any:
    if not client:
        raise RuntimeError("OpenAI client is not configured")
    return run_guarded_llm_call(client.chat.completions.create, **kwargs)


# =============================================================================
# ROUTE + BUDGET CONFIG
# =============================================================================

_DETAIL_RE = re.compile(
    r"\b(detail|detailed|explain|why|how|mechanism|more info|tell me more|in detail|everything|all|each)\b",
    re.IGNORECASE,
)

ALLOWED_ROUTES = [
    "health_issue_overview",
    "health_issue_detailed_overview",
    "hi_symptoms_overview",
    "hi_symptom_relationship",
    "hi_symptom_product_relationship",
    "hi_symptom_product_ingredient_docs",
    "hi_product_relationship",
    "hi_product_ingredient_docs",
    "product_details",
    "product_ingredients_list",
    "hi_remedy_relationship",
    "hi_remedy_instructions",
    "baseline_products",
    "baseline_remedies",
    "hi_foods_overview",
    "hi_food_include_overview",
    "hi_food_avoid_overview",
    "hi_food_relationship",
    "symptom_overview",
    "red_flags",
    "confirmed_symptoms_list",
    "reset_session",
    "unknown",
]

ENTITY_ARG_KEYS = {
    "product_name",
    "symptom_name",
    "remedy_name",
    "ingredient_name",
    "food_name",
}

ROUTE_REQUIRED_ARGS: dict[str, tuple[str, ...]] = {
    route_key: tuple(config.get("requires", []) or [])
    for route_key, config in AVAILABLE_ROUTES.items()
}


def _budget_for_message(user_message: str) -> tuple[int, str]:
    """
    Returns (max_routes, response_depth).
    - normal: max 2 routes
    - deep:   max 4 routes
    """
    if _DETAIL_RE.search(user_message or ""):
        return 4, "deep"
    return 2, "normal"


def _safe_json_loads(text: str) -> Optional[dict]:
    try:
        return json.loads(text)
    except Exception:
        return None


def _strip_json_fences(text: str) -> str:
    t = (text or "").strip()
    if t.startswith("```"):
        parts = t.split("```")
        if len(parts) >= 2:
            t = parts[1]
            t = t.strip()
            if t.lower().startswith("json"):
                t = t[4:].strip()
    return t.strip()


def _has_any(text: str, patterns: tuple[str, ...]) -> bool:
    lowered = (text or "").lower()
    return any(pattern in lowered for pattern in patterns)


def _extract_product_detail_fields(user_message: str) -> list[str]:
    fields: list[str] = []
    if _has_any(user_message, ("dose", "dosage", "how much", "how many", "mg")):
        fields.append("dosage")
    if _has_any(user_message, ("warning", "warnings", "side effect", "side effects", "safe", "risk")):
        fields.extend(["warnings", "side_effects"])
    if _has_any(user_message, ("how to use", "how do i use", "directions", "when to take", "how to take")):
        fields.append("directions")
    if _has_any(user_message, ("how long", "duration", "days", "weeks")):
        fields.append("duration")
    deduped: list[str] = []
    for field in fields:
        if field not in deduped:
            deduped.append(field)
    return deduped


def _normalize_entity_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def _dedupe_entity_values(values: list[Any]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        text = str(value or "").strip()
        key = _normalize_entity_text(text)
        if not text or key in seen:
            continue
        seen.add(key)
        result.append(text)
    return result


def _session_entity_catalog(session_state: dict) -> dict[str, list[str]]:
    product_names: list[Any] = []
    product_names.extend(session_state.get("recommended_products", {}).get("baseline", []) or [])
    for targeted in session_state.get("recommended_products", {}).get("symptom_targeted", []) or []:
        product_names.extend(targeted.get("product_names", []) or [])

    return {
        "product_name": _dedupe_entity_values(product_names),
        "symptom_name": _dedupe_entity_values(
            [symptom.get("name") for symptom in session_state.get("confirmed_symptoms", []) if symptom.get("name")]
        ),
        "remedy_name": _dedupe_entity_values(session_state.get("recommended_remedies", {}).get("baseline", []) or []),
        "ingredient_name": _dedupe_entity_values(session_state.get("ingredient_names", []) or []),
        "food_name": _dedupe_entity_values(session_state.get("food_names", []) or []),
    }


def _matches_known_entity(value: Any, known_values: list[str]) -> bool:
    query = _normalize_entity_text(value)
    if not query:
        return False
    for known in known_values:
        candidate = _normalize_entity_text(known)
        if not candidate:
            continue
        if query == candidate:
            return True
        if len(query) >= 4 and query in candidate:
            return True
        if len(candidate) >= 4 and candidate in query:
            return True
    return False


def _route_call_with_backfilled_args(call: dict, resolved_entities: dict) -> tuple[str | None, dict]:
    route_key = normalize_route_name(call.get("route_key") or "")
    args = call.get("args") or {}
    if not isinstance(args, dict):
        args = {}
    args = dict(args)

    route_config = AVAILABLE_ROUTES.get(route_key, {})
    route_entity_arg_keys = {
        key
        for key in (
            tuple(route_config.get("requires", []) or ())
            + tuple(route_config.get("optional", []) or ())
        )
        if key in ENTITY_ARG_KEYS
    }

    for key in tuple(args):
        if key in ENTITY_ARG_KEYS and key not in route_entity_arg_keys:
            args.pop(key, None)

    for key in route_entity_arg_keys:
        if not args.get(key) and resolved_entities.get(key):
            args[key] = resolved_entities[key]

    for relationship_key in ("relationship_type", "include_or_avoid"):
        relationship_value = args.get(relationship_key)
        if relationship_value and relationship_value not in {"include", "avoid"}:
            args.pop(relationship_key, None)

    return route_key, args


def _validate_route_call(
    call: dict,
    resolved_entities: dict,
    session_state: dict,
) -> tuple[dict | None, str | None]:
    route_key, args = _route_call_with_backfilled_args(call, resolved_entities)
    if not route_key or route_key == "unknown":
        return None, "unknown_route"
    if route_key not in ALLOWED_ROUTES:
        return None, f"route_not_allowed:{route_key}"

    required_args = ROUTE_REQUIRED_ARGS.get(route_key, ())
    missing_args = [key for key in required_args if not args.get(key)]
    if missing_args:
        return None, f"missing_args:{route_key}:{','.join(missing_args)}"

    entity_catalog = _session_entity_catalog(session_state)
    for arg_key in ENTITY_ARG_KEYS:
        value = args.get(arg_key)
        if not value:
            continue
        known_values = entity_catalog.get(arg_key) or []
        if known_values and not _matches_known_entity(value, known_values):
            return None, f"unknown_entity:{arg_key}:{value}"

    return {"route_key": route_key, "args": args}, None


def _clean_route_calls(
    route_calls: list,
    resolved_entities: dict,
    session_state: dict,
    max_routes: int,
) -> tuple[list[dict], list[str]]:
    cleaned_calls: list[dict] = []
    rejected_reasons: list[str] = []
    seen: set[tuple[str, str]] = set()

    for call in route_calls[:max_routes]:
        if not isinstance(call, dict):
            rejected_reasons.append("invalid_call")
            continue
        cleaned, reason = _validate_route_call(call, resolved_entities, session_state)
        if cleaned is None:
            if reason:
                rejected_reasons.append(reason)
            continue
        signature = (cleaned["route_key"], json.dumps(cleaned.get("args") or {}, sort_keys=True, default=str))
        if signature in seen:
            continue
        seen.add(signature)
        cleaned_calls.append(cleaned)

    return cleaned_calls, rejected_reasons


def _fallback_route_plan(user_message: str, session_state: dict, resolved_entities: dict) -> dict:
    """
    Deterministic planner used when the LLM is unavailable or returns invalid output.
    """
    lowered = (user_message or "").lower()
    _, response_depth = _budget_for_message(user_message)
    route_calls: list[dict[str, Any]] = []
    intent = "unknown"
    needs_clarification = False
    clarifying_question = None

    def add(route_key: str, **args: Any) -> None:
        if len(route_calls) >= (4 if response_depth == "deep" else 2):
            return
        route_calls.append({"route_key": route_key, "args": {k: v for k, v in args.items() if v}})

    product_name = resolved_entities.get("product_name")
    symptom_name = resolved_entities.get("symptom_name")
    remedy_name = resolved_entities.get("remedy_name")
    ingredient_name = resolved_entities.get("ingredient_name")
    food_name = resolved_entities.get("food_name")

    if _has_any(lowered, ("reset", "start over", "restart", "new consultation", "clear session")):
        intent = "reset"
        add("reset_session")
    elif _has_any(lowered, ("what symptoms", "which symptoms", "my symptoms", "confirmed symptoms")):
        intent = "show_confirmed_symptoms"
        add("confirmed_symptoms_list")
    elif _has_any(lowered, ("danger", "emergency", "red flag", "doctor", "urgent", "hospital")):
        intent = "safety_red_flags"
        add("red_flags")
    elif food_name:
        intent = "food_detail"
        include_or_avoid = "avoid" if _has_any(lowered, ("avoid", "bad", "harmful", "not eat")) else None
        add("hi_food_relationship", food_name=food_name, include_or_avoid=include_or_avoid)
    elif _has_any(lowered, ("food", "foods", "diet", "eat", "nutrition")):
        intent = "diet_foods"
        if _has_any(lowered, ("avoid", "not eat", "limit")):
            add("hi_food_avoid_overview")
        elif _has_any(lowered, ("eat", "include", "add", "good food", "recommended food")):
            add("hi_food_include_overview")
        else:
            add("hi_foods_overview")
    elif remedy_name:
        if _has_any(lowered, ("instruction", "instructions", "how to", "steps", "duration", "how long", "warning")):
            intent = "remedy_info"
            add("hi_remedy_instructions", remedy_name=remedy_name)
        else:
            intent = "remedy_condition_link"
            add("hi_remedy_relationship", remedy_name=remedy_name)
    elif product_name and ingredient_name and symptom_name:
        intent = "ingredient_detail"
        add(
            "hi_symptom_product_ingredient_docs",
            symptom_name=symptom_name,
            product_name=product_name,
            ingredient_name=ingredient_name,
        )
    elif product_name and ingredient_name:
        intent = "ingredient_detail"
        add("hi_product_ingredient_docs", product_name=product_name, ingredient_name=ingredient_name)
    elif product_name and _has_any(lowered, ("ingredient", "ingredients", "composition", "what's in", "what is in")):
        intent = "product_ingredients"
        add("product_ingredients_list", product_name=product_name)
    elif product_name:
        detail_fields = _extract_product_detail_fields(lowered)
        if detail_fields:
            intent = "product_info"
            add("product_details", product_name=product_name, fields=detail_fields)
        elif symptom_name:
            intent = "product_symptom_link"
            add("hi_symptom_product_relationship", symptom_name=symptom_name, product_name=product_name)
        else:
            intent = "product_condition_link"
            add("hi_product_relationship", product_name=product_name)
    elif symptom_name and _has_any(lowered, ("why", "how", "related", "link", "connection")):
        intent = "symptom_condition_link"
        add("hi_symptom_relationship", symptom_name=symptom_name)
    elif symptom_name:
        intent = "symptom_info"
        add("symptom_overview", symptom_name=symptom_name)
    elif _has_any(lowered, ("what product", "which product", "recommended product", "what did you recommend")):
        intent = "product_info"
        add("baseline_products")
    elif _has_any(lowered, ("what remedy", "which remedy", "recommended remedy")):
        intent = "remedy_info"
        add("baseline_remedies")
    elif _has_any(lowered, ("detail", "detailed", "deep dive", "mechanism", "in depth")):
        intent = "condition_details"
        add("health_issue_detailed_overview")
    elif _has_any(lowered, ("condition", "disease", "health issue", "tell me about", "what is this")):
        intent = "condition_info"
        add("health_issue_overview")
    else:
        needs_clarification = True
        clarifying_question = "Please ask using the item name and what you want to know about it."

    return {
        "intent": intent,
        "targets": {
            "condition_name": session_state.get("condition_name"),
            "symptom_name": symptom_name,
            "product_name": product_name,
            "remedy_name": remedy_name,
            "ingredient_name": ingredient_name,
            "food_name": food_name,
        },
        "route_calls": route_calls if not needs_clarification else [],
        "response_depth": response_depth,
        "needs_clarification": needs_clarification,
        "clarifying_question": clarifying_question,
    }


def _validated_fallback_route_plan(
    user_message: str,
    session_state: dict,
    resolved_entities: dict,
    max_routes: int | None = None,
    response_depth: str | None = None,
) -> dict:
    fallback = _fallback_route_plan(user_message, session_state, resolved_entities)
    if response_depth in {"normal", "deep"}:
        fallback["response_depth"] = response_depth

    if fallback.get("needs_clarification"):
        fallback["route_calls"] = []
        return fallback

    fallback_depth = fallback.get("response_depth") if fallback.get("response_depth") in {"normal", "deep"} else "normal"
    max_routes_enforced = max_routes or (4 if fallback_depth == "deep" else 2)
    fallback_calls, rejected_reasons = _clean_route_calls(
        fallback.get("route_calls") or [],
        resolved_entities,
        session_state,
        max_routes_enforced,
    )
    if fallback_calls:
        fallback["route_calls"] = fallback_calls
        return fallback

    fallback["needs_clarification"] = True
    fallback["clarifying_question"] = (
        fallback.get("clarifying_question")
        or "Could you mention the specific product, symptom, remedy, food, or ingredient you mean?"
    )
    fallback["route_calls"] = []
    logger.info("Deterministic fallback requires clarification after validation rejected=%s", rejected_reasons)
    return fallback


# =============================================================================
# SESSION STATE SCHEMA
# =============================================================================

def build_session_state(session: dict) -> dict:
    """
    Build the session state used by the pipeline.

    Required structure post-recommendation:
    - condition_id, condition_name
    - confirmed_symptoms[]
    - recommended_products (baseline + symptom-targeted)
    - recommended_remedies (baseline + symptom-targeted)
    - ingredient_names (best-effort union from docs + formulation)
    - food_names (best-effort from HI<->Food links)
    - last_opened_item (what user last clicked/opened)
    - last_mentioned_entities (from previous turns)
    """
    health_issue = session.get("health_issue") or {}
    confirmed_symptoms = session.get("confirmed_symptoms", []) or []

    # Baseline products
    baseline_product_ids = health_issue.get("baseline_product_ids", []) or []
    baseline_products = _fetch_by_ids("products", baseline_product_ids)
    baseline_product_names = [p.get("name") for p in baseline_products if p.get("name")]

    # Symptom-targeted products from disease_symptoms links (based on confirmed symptoms)
    symptom_targeted_products = []
    disease_symptoms = _get_dataset("disease_symptoms")
    for symptom in confirmed_symptoms:
        symptom_id = symptom.get("id")
        if not symptom_id:
            continue
        for link in disease_symptoms:
            if link.get("disease_id") == health_issue.get("id") and link.get("symptom_id") == symptom_id:
                for chunk in link.get("doc_ingredient_chunks", []) or []:
                    product_id = chunk.get("product_id")
                    if not product_id:
                        continue
                    products = _fetch_by_ids("products", [product_id])
                    if products:
                        symptom_targeted_products.append(
                            {
                                "symptom_name": symptom.get("name"),
                                "product_names": [products[0].get("name")],
                            }
                        )

    # Baseline remedies
    baseline_remedy_ids = health_issue.get("baseline_remedy_ids", []) or []
    baseline_remedies = _fetch_by_ids("remedies", baseline_remedy_ids)
    baseline_remedy_names = [r.get("name") for r in baseline_remedies if r.get("name")]

    # Ingredient names (best effort): from baseline_product_docs and disease_symptoms chunks, plus formulations
    ingredient_names: set[str] = set()
    for doc in (health_issue.get("baseline_product_docs") or []):
        for ch in (doc.get("ingredient_chunks") or []):
            if ch.get("ingredient"):
                ingredient_names.add(str(ch.get("ingredient")).strip())
    for link in disease_symptoms:
        if link.get("disease_id") != health_issue.get("id"):
            continue
        for pchunk in (link.get("doc_ingredient_chunks") or []):
            for ing in (pchunk.get("ingredients") or []):
                if ing.get("ingredient"):
                    ingredient_names.add(str(ing.get("ingredient")).strip())
    for p in baseline_products:
        for ing in (p.get("formulation") or []):
            if isinstance(ing, dict) and ing.get("ingredient"):
                ingredient_names.add(str(ing.get("ingredient")).strip())
            elif isinstance(ing, str) and ing.strip():
                ingredient_names.add(ing.strip())

    # Foods (best effort): from HI<->Food links + foods dataset
    food_names: set[str] = set()
    try:
        health_issue_id = health_issue.get("id")
        hi_foods = _get_dataset("health_issue_foods")
        foods = _get_dataset("foods")
        foods_map = {f.get("id"): f for f in foods if f.get("id")}
        for link in hi_foods:
            if link.get("health_issue_id") != health_issue_id:
                continue
            fid = link.get("food_id")
            food = foods_map.get(fid) or {}
            if food.get("name"):
                food_names.add(str(food.get("name")).strip())
    except Exception:
        # If dataset missing, just skip; pipeline still works.
        pass

    return {
        "condition_id": health_issue.get("id"),
        "condition_name": health_issue.get("name", "unknown condition"),
        "confirmed_symptoms": [
            {"name": s.get("name"), "id": s.get("id"), "user_context": s.get("user_context")}
            for s in confirmed_symptoms
            if s.get("id") or s.get("name")
        ],
        "recommended_products": {
            "baseline": baseline_product_names,
            "symptom_targeted": symptom_targeted_products,
        },
        "recommended_remedies": {
            "baseline": baseline_remedy_names,
            "symptom_targeted": [],  # extend later
        },
        "ingredient_names": sorted([x for x in ingredient_names if x]),
        "food_names": sorted([x for x in food_names if x]),
        "last_opened_item": session.get("last_opened_item"),
        "last_mentioned_entities": session.get("last_mentioned_entities", {}) or {},
    }


# =============================================================================
# STAGE 1: ENTITY RESOLVER
# =============================================================================

def resolve_entities(user_message: str, session_state: dict) -> dict:
    """
    Deterministic entity resolution.

    Resolves "this/it/that" + substring name matching against session context.
    Returns resolved entity names that can be passed to routes.
    """
    resolved: dict[str, Any] = {
        "product_name": None,
        "symptom_name": None,
        "remedy_name": None,
        "ingredient_name": None,
        "food_name": None,
        "condition_name": session_state.get("condition_name"),
        "multiple_products": None,
        "multiple_remedies": None,
    }

    msg = user_message or ""
    message_lower = msg.lower()

    # Known entities from session
    all_products: list[str] = []
    all_products.extend(session_state.get("recommended_products", {}).get("baseline", []) or [])
    for st in session_state.get("recommended_products", {}).get("symptom_targeted", []) or []:
        all_products.extend(st.get("product_names", []) or [])
    all_products = [p for p in all_products if p]

    all_symptoms = [s.get("name") for s in session_state.get("confirmed_symptoms", []) if s.get("name")]
    all_remedies = session_state.get("recommended_remedies", {}).get("baseline", []) or []
    all_ingredients = session_state.get("ingredient_names", []) or []
    all_foods = session_state.get("food_names", []) or []

    # Pronoun references
    pronouns = ["this", "it", "that", "the product", "the remedy", "the symptom", "this ingredient", "this food", "that food"]
    has_pronoun = any(p in message_lower for p in pronouns)

    # last_opened_item gets first priority for pronouns
    last_opened = session_state.get("last_opened_item") or {}
    if has_pronoun and last_opened:
        item_type = last_opened.get("type")
        item_name = last_opened.get("name")
        if item_type == "product" and item_name:
            resolved["product_name"] = item_name
        elif item_type == "symptom" and item_name:
            resolved["symptom_name"] = item_name
        elif item_type == "remedy" and item_name:
            resolved["remedy_name"] = item_name
        elif item_type == "ingredient" and item_name:
            resolved["ingredient_name"] = item_name
            resolved["product_name"] = last_opened.get("product_name")
        elif item_type == "food" and item_name:
            resolved["food_name"] = item_name

    # last_mentioned_entities fallback for pronouns
    last_mentioned = session_state.get("last_mentioned_entities", {}) or {}
    if has_pronoun:
        if not resolved["product_name"] and last_mentioned.get("product_name"):
            resolved["product_name"] = last_mentioned.get("product_name")
        if not resolved["symptom_name"] and last_mentioned.get("symptom_name"):
            resolved["symptom_name"] = last_mentioned.get("symptom_name")
        if not resolved["remedy_name"] and last_mentioned.get("remedy_name"):
            resolved["remedy_name"] = last_mentioned.get("remedy_name")
        if not resolved["ingredient_name"] and last_mentioned.get("ingredient_name"):
            resolved["ingredient_name"] = last_mentioned.get("ingredient_name")
        if not resolved["food_name"] and last_mentioned.get("food_name"):
            resolved["food_name"] = last_mentioned.get("food_name")

    # Exact-ish substring match (fast + deterministic)
    for product in all_products:
        if product and product.lower() in message_lower:
            resolved["product_name"] = product
            break

    for symptom in all_symptoms:
        if symptom and symptom.lower() in message_lower:
            resolved["symptom_name"] = symptom
            break

    for remedy in all_remedies:
        if remedy and remedy.lower() in message_lower:
            resolved["remedy_name"] = remedy
            break

    # Ingredient matching (substring; keep deterministic)
    for ing in all_ingredients:
        ing_l = (ing or "").lower().strip()
        if ing_l and ing_l in message_lower:
            resolved["ingredient_name"] = ing
            break

    # Food matching (substring; keep deterministic)
    for f in all_foods:
        f_l = (f or "").lower().strip()
        if f_l and f_l in message_lower:
            resolved["food_name"] = f
            break

    # Baseline product reference
    baseline_products = session_state.get("recommended_products", {}).get("baseline", []) or []
    if "baseline product" in message_lower or "recommended product" in message_lower:
        if len(baseline_products) == 1:
            resolved["product_name"] = baseline_products[0]
        elif len(baseline_products) > 1:
            resolved["multiple_products"] = baseline_products

    # Baseline remedy reference
    baseline_remedies = session_state.get("recommended_remedies", {}).get("baseline", []) or []
    if "baseline remedy" in message_lower or "recommended remedy" in message_lower:
        if len(baseline_remedies) == 1:
            resolved["remedy_name"] = baseline_remedies[0]
        elif len(baseline_remedies) > 1:
            resolved["multiple_remedies"] = baseline_remedies

    # Clean up None-ish multiples
    if not resolved.get("multiple_products"):
        resolved["multiple_products"] = None
    if not resolved.get("multiple_remedies"):
        resolved["multiple_remedies"] = None

    return resolved


# =============================================================================
# STAGE 2: ROUTE PLANNER (PROMPT 1)
# =============================================================================

ROUTER_SYSTEM_PROMPT = """You are the Follow-Up Router for The Invisible Healer.
You do NOT answer the user directly.
You ONLY return a JSON plan that selects from the allowed logical routes.
These routes are internal logical data retrieval routes (not HTTP endpoints).

CANONICAL ROUTES (route_key):
- health_issue_overview
- health_issue_detailed_overview
- hi_symptoms_overview
- hi_symptom_relationship (requires symptom_name)
- hi_symptom_product_relationship (requires symptom_name; product optional)
- hi_symptom_product_ingredient_docs (requires symptom_name + product_name + ingredient_name)
- hi_product_relationship (requires product_name)
- hi_product_ingredient_docs (requires product_name + ingredient_name)
- product_details (requires product_name)
- product_ingredients_list (requires product_name)
- hi_remedy_relationship (requires remedy_name)
- hi_remedy_instructions (requires remedy_name)
- baseline_products
- baseline_remedies

FOODS (NEW plan, allowed):
- hi_foods_overview
- hi_food_include_overview
- hi_food_avoid_overview
- hi_food_relationship (requires food_name)
- symptom_overview
- red_flags
- confirmed_symptoms_list
- reset_session
- unknown

GOALS:
1) Minimize data: choose the smallest set of routes needed.
2) Stay grounded: citations required later (executor/composer handle).
3) Avoid dosage hallucination: only show dosage from backend; use mode="no_dosage" for product_details unless user asks dosage.
4) Handle pronouns: use resolved_entities and last_opened_item context.

ROUTE_BUDGET:
- response_depth="normal": max_routes=2
- response_depth="deep": max_routes=4

INPUTS YOU RECEIVE:
- user_message
- session_context
- resolved_entities

OUTPUT JSON:
{
  "intent": "condition_info|condition_details|condition_symptoms|symptom_info|symptom_condition_link|product_info|product_condition_link|product_ingredients|ingredient_detail|product_symptom_link|remedy_info|remedy_condition_link|safety_red_flags|diet_foods|food_detail|show_confirmed_symptoms|reset|unknown",
  "targets": {"condition_name":string|null,"symptom_name":string|null,"product_name":string|null,"remedy_name":string|null,"ingredient_name":string|null,"food_name":string|null},
  "route_calls": [{"route_key":"...","args":{"symptom_name?":"...","product_name?":"...","remedy_name?":"...","ingredient_name?":"...","food_name?":"...","relationship_type?":"include|avoid","include_or_avoid?":"include|avoid","mode?":"no_dosage|default"}}],
  "response_depth": "normal|deep",
  "needs_clarification": boolean,
  "clarifying_question": string|null
}

RULES:
- If needs_clarification is true => route_calls MUST be [].
- Emit canonical route keys only. Compatibility aliases are normalized internally.
- Prefer the most specific canonical route:
  - Condition details => health_issue_detailed_overview
  - Condition symptoms list => hi_symptoms_overview
  - Product/condition relationship => hi_product_relationship
  - Remedy/condition relationship => hi_remedy_relationship
  - Foods list => hi_foods_overview (or include/avoid subroutes)
  - Single food "why include/avoid" => hi_food_relationship
- Ingredient list => product_ingredients_list
- Single ingredient deep dive => hi_product_ingredient_docs or hi_symptom_product_ingredient_docs
- Symptom+product link => hi_symptom_product_relationship
- Always keep within budget.
Return JSON only.
"""


def plan_routes(user_message: str, session_state: dict, resolved_entities: dict) -> dict:
    """
    Stage 2: Use LLM to plan which routes to call.
    """
    max_routes, inferred_depth = _budget_for_message(user_message)

    context_json = json.dumps(
        {
            "condition_name": session_state.get("condition_name"),
            "confirmed_symptoms": [s.get("name") for s in session_state.get("confirmed_symptoms", [])],
            "recommended_products": session_state.get("recommended_products"),
            "recommended_remedies": session_state.get("recommended_remedies"),
            "ingredient_names_sample": (session_state.get("ingredient_names") or [])[:25],
            "food_names_sample": (session_state.get("food_names") or [])[:25],
            "last_opened_item": session_state.get("last_opened_item"),
            "last_mentioned_entities": session_state.get("last_mentioned_entities"),
        },
        indent=2,
    )
    resolved_json = json.dumps(resolved_entities, indent=2)

    user_prompt = f"""User message: "{user_message}"

Max routes allowed: {max_routes}
Preferred response_depth: {inferred_depth}

Session context:
{context_json}

Resolved entities:
{resolved_json}

Plan the route calls (JSON only)."""

    if not client:
        return _validated_fallback_route_plan(user_message, session_state, resolved_entities, max_routes, inferred_depth)

    try:
        resp = _create_chat_completion(
            model=LLM_MODEL,
            temperature=0,
            max_tokens=650,
            messages=[
                {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw = _strip_json_fences(resp.choices[0].message.content or "")
        result = _safe_json_loads(raw)

        if not isinstance(result, dict):
            raise ValueError("Planner did not return valid JSON object")

        # Enforce response_depth + route budget even if LLM ignores it
        result_depth = result.get("response_depth") or inferred_depth
        if result_depth not in {"normal", "deep"}:
            result_depth = inferred_depth
        max_routes_enforced = 4 if result_depth == "deep" else 2

        route_calls = result.get("route_calls") or []
        if not isinstance(route_calls, list):
            route_calls = []
        route_calls = route_calls[:max_routes_enforced]

        cleaned_calls, rejected_reasons = _clean_route_calls(
            route_calls,
            resolved_entities,
            session_state,
            max_routes_enforced,
        )

        result["route_calls"] = cleaned_calls
        result["response_depth"] = result_depth

        # Guard: if planner says clarify, wipe route_calls
        if result.get("needs_clarification"):
            result["route_calls"] = []
        elif not cleaned_calls:
            fallback = _validated_fallback_route_plan(
                user_message,
                session_state,
                resolved_entities,
                max_routes_enforced,
                result_depth,
            )
            if fallback.get("route_calls"):
                logger.info(
                    "Route plan replaced by deterministic fallback after validation rejected: %s",
                    rejected_reasons,
                )
                return fallback

            fallback_rejected = not bool(fallback.get("route_calls"))
            logger.info(
                "Route plan requires clarification after validation rejected=%s fallback_rejected=%s",
                rejected_reasons,
                fallback_rejected,
            )
            return fallback

        logger.info(
            "Route plan: %s -> intent=%s routes=%s depth=%s",
            (user_message or "")[:60],
            result.get("intent"),
            len(result.get("route_calls") or []),
            result.get("response_depth"),
        )
        return result

    except Exception as e:
        logger.error(f"Route planning failed: {e}")
        return _validated_fallback_route_plan(user_message, session_state, resolved_entities, max_routes, inferred_depth)


# =============================================================================
# STAGE 3: ROUTE EXECUTOR (PROMPT 2)
# =============================================================================

EXECUTOR_SYSTEM_PROMPT = """You are a Route Executor for The Invisible Healer.
You receive:
- route_key
- args (e.g., product_name, symptom_name, etc.)
- condition_name
- confirmed_symptoms
- data_sources: pre-fetched JSON data for this route (from backend)
- citation_sources: list of {label, url}

You MUST:
- Write layman-friendly content.
- Use ONLY the provided data_sources.
- Produce short, structured blocks. No long dumps.
- Attach at least one citation per block from citation_sources.
- Never invent dosage. If dosage exists in data_sources, present it ONLY if mode is "default" (not "no_dosage").

OUTPUT JSON:
{
  "blocks": [
    {"title": "...", "content": "...", "citations": [{"label":"...","url":"..."}]}
  ],
  "entities_used": {"product_name?": "...", "symptom_name?": "...", "remedy_name?": "...", "ingredient_name?": "...", "food_name?": "..."}
}
"""


def execute_route(route_key: str, args: dict, session: dict, session_state: dict) -> dict:
    """
    Stage 3: Execute a single route and return blocks + citations.
    """
    # followup_pipeline.py is in chat/, llm_router is chat/llm_router/
    from ..llm_router.fetchers import fetch_route_data  # noqa: WPS433

    raw_result = fetch_route_data(route_key, args, session)
    if not raw_result.get("success"):
        # Still include a condition citation so composer can keep citation rule
        fallback_cite = _default_condition_citation(session_state)
        return {
            "blocks": [
                {
                    "title": "Error",
                    "content": raw_result.get("error", "Could not fetch data"),
                    "citations": [fallback_cite] if fallback_cite else [],
                }
            ],
            "entities_used": {},
        }

    data = raw_result.get("data", {}) or {}
    citations = _build_citations_for_route(route_key, data, session_state)

    mode = (args or {}).get("mode", "default")

    # Simple routes => direct formatting
    if route_key in {"baseline_products", "baseline_remedies", "confirmed_symptoms_list", "red_flags"}:
        return _direct_format_route(route_key, data, citations, session_state)

    if not client:
        from ..llm_router.formatters import format_response as deterministic_format_response  # noqa: WPS433

        session_context = {
            "health_issue_name": session_state.get("condition_name"),
            "current_route_params": args,
        }
        formatted = deterministic_format_response(route_key, raw_result, "", session_context)
        return {
            "blocks": [
                {
                    "title": route_key.replace("_", " ").title(),
                    "content": formatted or json.dumps(data, indent=2)[:700],
                    "citations": citations,
                }
            ],
            "entities_used": {key: value for key, value in (args or {}).items() if isinstance(value, str) and value},
        }

    # Otherwise use LLM executor
    return _llm_format_route(route_key, args, data, citations, session_state, mode)


def _default_condition_citation(session_state: dict) -> Optional[dict]:
    cid = session_state.get("condition_id")
    cname = session_state.get("condition_name") or "Condition"
    if not cid:
        return None
    return {"label": f"{cname} Profile", "url": f"/health-issues/{cid}"}


def _build_citations_for_route(route_key: str, data: dict, session_state: dict) -> list[dict]:
    """
    Build citation sources for a route's data.
    Always try to include at least condition profile citation.
    """
    citations: list[dict] = []
    condition_id = session_state.get("condition_id")
    condition_name = session_state.get("condition_name") or "Condition"

    def add_condition():
        if condition_id:
            citations.append({"label": f"{condition_name} Overview", "url": f"/health-issues/{condition_id}"})

    # Condition routes
    if route_key in {"health_issue_overview", "condition_overview", "health_issue_detailed_overview"}:
        cid = data.get("id") or condition_id
        cname = data.get("name") or condition_name
        if cid:
            citations.append({"label": f"{cname} Profile", "url": f"/health-issues/{cid}"})
        else:
            add_condition()
        return citations

    if route_key in {"health_issue_symptoms", "hi_symptoms_overview"}:
        add_condition()
        return citations

    # Foods (new plan + legacy)
    if route_key in {"hi_foods_overview", "hi_food_include_overview", "hi_food_avoid_overview", "food_recommendations"}:
        if condition_id:
            citations.append({"label": f"Dietary Guide for {condition_name}", "url": f"/health-issues/{condition_id}#diet"})
        else:
            add_condition()
        return citations

    if route_key == "hi_food_relationship":
        food_id = data.get("food_id") or data.get("id")
        food_name = data.get("food_name") or data.get("name") or "Food"
        if food_id:
            citations.append({"label": f"{food_name} Food Page", "url": f"/foods/{food_id}"})
        if condition_id:
            citations.append({"label": f"Dietary Guide for {condition_name}", "url": f"/health-issues/{condition_id}#diet"})
        else:
            add_condition()
        return citations

    # Product-related routes
    if route_key in {
        "hi_product_relationship",
        "hi_product_formulation",
        "product_disease_relationship",
        "product_details",
        "product_ingredients_list",
        "hi_product_ingredient_docs",
        "specific_ingredient_benefit",
        "symptom_product_direct",
        "hi_symptom_rec_products",
        "product_symptom_relationship",
        "hi_symptom_product_relationship",
        "hi_symptom_product_ingredient_docs",
    }:
        product_id = data.get("product_id") or data.get("id")
        product_name = data.get("product_name") or data.get("name")
        if product_id:
            citations.append({"label": f"{product_name} Product Profile", "url": f"/products/{product_id}"})
        add_condition()
        symptom_id = data.get("symptom_id")
        symptom_name = data.get("symptom_name")
        if symptom_id:
            citations.append({"label": f"{symptom_name} Information", "url": f"/symptoms/{symptom_id}"})
        return citations

    # Symptom routes
    if route_key in {"symptom_overview", "hi_symptom_relationship", "symptom_disease_relationship"}:
        symptom_id = data.get("id") or data.get("symptom_id")
        symptom_name = data.get("name") or data.get("symptom_name") or "Symptom"
        if symptom_id:
            citations.append({"label": f"{symptom_name} Information", "url": f"/symptoms/{symptom_id}"})
        add_condition()
        return citations

    # Remedy routes
    if route_key in {"remedy_details", "remedy_disease_relationship", "hi_remedy_relationship", "hi_remedy_instructions"}:
        remedy_id = data.get("id") or data.get("remedy_id")
        remedy_name = data.get("name") or data.get("remedy_name") or "Remedy"
        if remedy_id:
            citations.append({"label": f"{remedy_name} Remedy Page", "url": f"/remedies/{remedy_id}"})
        add_condition()
        return citations

    # Red flags / confirmed symptoms
    if route_key == "red_flags":
        if condition_id:
            citations.append({"label": "When to Seek Medical Care", "url": f"/health-issues/{condition_id}#red-flags"})
        else:
            add_condition()
        return citations

    if route_key == "confirmed_symptoms_list":
        add_condition()
        return citations

    # Default
    add_condition()
    return citations


def _direct_format_route(route_key: str, data: dict, citations: list[dict], session_state: dict) -> dict:
    """
    Direct formatting for simple routes (no LLM needed).
    Ensures at least one citation if possible.
    """
    blocks: list[dict] = []
    entities_used: dict[str, str] = {}

    if not citations:
        fallback = _default_condition_citation(session_state)
        if fallback:
            citations = [fallback]

    if route_key == "baseline_products":
        products = data.get("products", []) or []
        lines = []
        for p in products:
            name = p.get("name") or "Unknown product"
            lines.append(f"• **{name}**")
            if p.get("dosage"):
                lines.append(f"  Dosage: {p.get('dosage')}")
        blocks.append(
            {
                "title": "Recommended Products",
                "content": "\n".join(lines) if lines else "No products found.",
                "citations": citations,
            }
        )

    elif route_key == "baseline_remedies":
        remedies = data.get("remedies", []) or []
        lines = []
        for r in remedies:
            name = r.get("name") or "Unknown remedy"
            lines.append(f"• **{name}**")
            if r.get("instructions"):
                txt = str(r.get("instructions"))
                lines.append(f"  {txt[:140]}{'...' if len(txt) > 140 else ''}")
        blocks.append(
            {
                "title": "Home Remedies",
                "content": "\n".join(lines) if lines else "No remedies found.",
                "citations": citations,
            }
        )

    elif route_key == "confirmed_symptoms_list":
        symptoms = data.get("symptoms", []) or []
        lines = [f"• {s.get('name')}" for s in symptoms if s.get("name")]
        blocks.append(
            {
                "title": "Your Confirmed Symptoms",
                "content": "\n".join(lines) if lines else "No symptoms confirmed.",
                "citations": citations,
            }
        )

    elif route_key == "red_flags":
        red_flags = data.get("red_flags", []) or []
        lines = []
        for rf in red_flags:
            urgency = (rf.get("urgency") or "").upper().strip()
            msg = rf.get("message") or rf.get("name") or "Warning sign"
            prefix = f"[{urgency}] " if urgency else ""
            lines.append(f"• {prefix}{msg}")
        blocks.append(
            {
                "title": "Warning Signs — Seek Medical Care If",
                "content": "\n".join(lines) if lines else "No specific red flags listed.",
                "citations": citations,
            }
        )

    return {"blocks": blocks, "entities_used": entities_used}


def _llm_format_route(
    route_key: str,
    args: dict,
    data: dict,
    citations: list[dict],
    session_state: dict,
    mode: str,
) -> dict:
    """Use LLM to format route data into blocks with citations."""
    if not citations:
        fallback = _default_condition_citation(session_state)
        if fallback:
            citations = [fallback]

    data_sources = json.dumps(data, indent=2)
    citations_json = json.dumps(citations, indent=2)

    user_prompt = f"""Route: {route_key}
Args: {json.dumps(args)}
Condition: {session_state.get('condition_name')}
Confirmed symptoms: {[s.get('name') for s in session_state.get('confirmed_symptoms', [])]}
Mode: {mode}

Data sources:
{data_sources}

Citation sources:
{citations_json}

Format this into blocks with citations (JSON only)."""

    try:
        resp = _create_chat_completion(
            model=LLM_MODEL,
            temperature=0.2,
            max_tokens=900,
            messages=[
                {"role": "system", "content": EXECUTOR_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw = _strip_json_fences(resp.choices[0].message.content or "")
        parsed = _safe_json_loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("Executor did not return valid JSON object")
        return parsed
    except Exception as e:
        logger.error(f"LLM route execution failed: {e}")
        return {
            "blocks": [
                {
                    "title": route_key.replace("_", " ").title(),
                    "content": json.dumps(data, indent=2)[:700],
                    "citations": citations,
                }
            ],
            "entities_used": args or {},
        }


# =============================================================================
# STAGE 4: COMPOSER (PROMPT 3)
# =============================================================================

COMPOSER_SYSTEM_PROMPT = """You are the Follow-Up Answer Composer for The Invisible Healer.
You answer the user using ONLY the provided route_outputs.
Do not dump raw text; be interactive and structured.

INPUT:
- user_message
- session_context (condition_name, confirmed_symptoms, recommended items)
- route_outputs: array of JSON objects {blocks:[...], ...}

OUTPUT RULES:
1) Start with a direct 1–2 sentence answer.
2) Then provide 2–6 short sections (based on blocks).
3) Always include citations at the end of each section in a "Source:" line.
4) Offer next-step options like:
   - "Want ingredients?"
   - "Want how it connects to your condition?"
   - "Want safety notes?"
   - "Want diet/foods?"
5) Safety: never tell user to stop meds; never prescribe; if emergency red flags, advise urgent care.

FORMAT:
- Use headings/bullets sparingly.
- Keep it readable and not too long unless response_depth is deep.
- Use markdown links for citations: [Label](url)
"""


def _format_citation_line(citations: list) -> str:
    valid_sources = [
        f"[{citation.get('label')}]({citation.get('url')})"
        for citation in citations
        if isinstance(citation, dict) and citation.get("label") and citation.get("url")
    ]
    return f"Source: {', '.join(valid_sources)}" if valid_sources else ""


def _compose_blocks_directly(route_outputs: list) -> str:
    parts: list[str] = []
    for output in route_outputs:
        for block in (output.get("blocks") or []):
            if not isinstance(block, dict):
                continue
            title = block.get("title") or "Information"
            content = block.get("content") or ""
            if title:
                parts.append(f"**{title}**")
            if content:
                parts.append(content)
            citation_line = _format_citation_line(block.get("citations") or [])
            if citation_line:
                parts.append(citation_line)
            parts.append("")
    return "\n".join(parts).strip()


def _should_skip_llm_composer(route_outputs: list, response_depth: str) -> bool:
    if response_depth == "deep":
        return False
    outputs_with_blocks = [
        output
        for output in route_outputs
        if isinstance(output, dict) and output.get("blocks")
    ]
    return len(outputs_with_blocks) == 1


def compose_response(user_message: str, session_state: dict, route_outputs: list, response_depth: str) -> str:
    """Stage 4: Compose the final response from route outputs."""
    if not route_outputs:
        return "I couldn't find relevant information for your question. Could you try rephrasing?"

    if not client or _should_skip_llm_composer(route_outputs, response_depth):
        direct_response = _compose_blocks_directly(route_outputs)
        if direct_response:
            return direct_response

    context_summary = f"""Condition: {session_state.get('condition_name')}
Confirmed symptoms: {[s.get('name') for s in session_state.get('confirmed_symptoms', [])]}
Response depth: {response_depth}"""

    outputs_json = json.dumps(route_outputs, indent=2)

    user_prompt = f"""User message: "{user_message}"

Session context:
{context_summary}

Route outputs:
{outputs_json}

Compose a helpful response."""

    try:
        resp = _create_chat_completion(
            model=LLM_MODEL,
            temperature=0.4,
            max_tokens=1100,
            messages=[
                {"role": "system", "content": COMPOSER_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception as e:
        logger.error(f"Composer failed: {e}")
        return _compose_blocks_directly(route_outputs)


# =============================================================================
# MAIN PIPELINE ENTRY POINT
# =============================================================================

def process_followup(user_message: str, session: dict) -> dict:
    """
    Main entry point for the follow-up pipeline.

    Returns:
        {
            "response": str,
            "entities_mentioned": dict,
            "intent": str,
            "route_keys": list[str],
            "needs_clarification": bool,
            "clarifying_question": str|None,
            "action": str|None
        }
    """
    session_state = build_session_state(session)

    # Stage 1
    resolved_entities = resolve_entities(user_message, session_state)
    logger.info(f"Resolved entities: {resolved_entities}")

    # Stage 2
    plan = plan_routes(user_message, session_state, resolved_entities)
    logger.info(
        "Route plan: intent=%s routes=%s depth=%s",
        plan.get("intent"),
        len(plan.get("route_calls", []) or []),
        plan.get("response_depth"),
    )

    if plan.get("needs_clarification"):
        return {
            "response": plan.get("clarifying_question", "Could you please clarify your question?"),
            "entities_mentioned": {},
            "intent": plan.get("intent", "unknown"),
            "route_keys": [],
            "needs_clarification": True,
            "clarifying_question": plan.get("clarifying_question"),
            "action": None,
        }

    if plan.get("intent") == "reset":
        return {
            "response": "I'll reset our conversation. Let's start fresh!",
            "entities_mentioned": {},
            "intent": "reset",
            "route_keys": ["reset_session"],
            "needs_clarification": False,
            "clarifying_question": None,
            "action": "reset",
        }

    # Stage 3
    route_outputs: list[dict] = []
    all_entities_used: dict[str, str] = {}

    for route_call in plan.get("route_calls", []) or []:
        route_key = route_call.get("route_key")
        args = route_call.get("args", {}) or {}
        if not route_key:
            continue

        output = execute_route(route_key, args, session, session_state)
        route_outputs.append(output)

        # Collect entities used
        entities = output.get("entities_used", {}) or {}
        for key, value in entities.items():
            if value:
                all_entities_used[key] = value

    # Also collect from plan targets
    targets = plan.get("targets", {}) or {}
    for key, value in targets.items():
        if value and key not in all_entities_used:
            all_entities_used[key] = value

    # Stage 4
    response_depth = plan.get("response_depth", "normal")
    final_response = compose_response(user_message, session_state, route_outputs, response_depth)
    route_keys = [call.get("route_key") for call in (plan.get("route_calls") or []) if call.get("route_key")]

    return {
        "response": final_response,
        "entities_mentioned": all_entities_used,
        "intent": plan.get("intent", "unknown"),
        "route_keys": route_keys,
        "needs_clarification": False,
        "clarifying_question": None,
        "action": None,
    }


# =============================================================================
# HELPER FUNCTIONS (DATA ACCESS)
# =============================================================================

def _get_dataset(table: str) -> list[dict]:
    orchestrator = get_orchestrator()
    return orchestrator.get_dataset(table) or []


def _fetch_by_ids(table: str, ids: list[str]) -> list[dict]:
    if not ids:
        return []
    dataset = _get_dataset(table)
    wanted = set(ids)
    return [item for item in dataset if item.get("id") in wanted]
