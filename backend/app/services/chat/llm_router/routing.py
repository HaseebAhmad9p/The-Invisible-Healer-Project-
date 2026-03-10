# backend/app/services/chat/llm_router/routing.py
"""
Routing logic: rule-based fast path and LLM-based routing.

Updated to align with the new Follow-Up Routing Plan routes in routes.py:
- health_issue_overview
- health_issue_detailed_overview
- hi_symptoms_overview
- hi_symptom_relationship
- hi_symptom_product_relationship
- hi_symptom_product_ingredient_docs
- hi_product_relationship
- hi_product_ingredient_docs
- hi_remedy_relationship
- hi_remedy_instructions

Backwards compatibility:
- normalize_route_name() still accepts legacy names.
- Rule-based routing now emits canonical new route keys.
"""

from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path
from typing import Optional, Dict, Any

from dotenv import load_dotenv
from openai import OpenAI

from ....core.config import get_settings

from .routes import (
    AVAILABLE_ROUTES,
    RE_RELATIONSHIP,
    RE_OVERVIEW,
    RE_DETAILED,
    RE_SYMPTOMS_LIST,
    RE_INGREDIENT_LIST,
    RE_INGREDIENT_DRILLDOWN,
    RE_PRODUCT_DETAILS,
    RE_PRODUCT_REFERENCE,
    RE_REMEDY_REFERENCE,
    RE_REMEDY_DETAILS,
    RE_RESET,
    RE_FOOD_REFERENCE,
    RE_FOODS_INCLUDE,
    RE_FOODS_AVOID,
    RE_FOOD_WHY,
    build_route_prompt,
    normalize_route_name,
    
)
from .utils import norm_text, find_best_name_match

load_dotenv(Path(__file__).resolve().parents[4] / ".env")

logger = logging.getLogger(__name__)

_settings = get_settings()
OPENAI_API_KEY = (_settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY") or "").strip()
if OPENAI_API_KEY:
    os.environ.setdefault("OPENAI_API_KEY", OPENAI_API_KEY)

client = OpenAI(api_key=OPENAI_API_KEY, timeout=10.0) if OPENAI_API_KEY else None

LLM_MODEL = os.getenv("LLM_MODEL", _settings.LLM_MODEL or "gpt-4o-mini")

# Default OFF per product request: rely on LLM semantic routing end-to-end.
USE_RULE_BASED_ROUTER = os.getenv("USE_RULE_BASED_ROUTER", "false").lower() == "true"

# Extra rule helpers (keep small; most routing should come from routes.py regexes)
_RE_CONDITION_WORDS = re.compile(
    r"\b(condition|disease|health issue|my issue|my disease|my condition)\b",
    re.IGNORECASE,
)
_RE_EXPLICIT_PRODUCT_WORDS = re.compile(
    r"\b(product|supplement|capsule|tablet|medicine|dose|dosage|ingredient)\b",
    re.IGNORECASE,
)
_RE_EXPLICIT_REMEDY_WORDS = re.compile(
    r"\b(remedy|home remedy|instructions?|how to|steps?|do i do|duration|warnings?)\b",
    re.IGNORECASE,
)


def _question_log_snippet(text: str, limit: int = 180) -> str:
    """Compact user question for logs to avoid giant terminal spam."""
    normalized = re.sub(r"\s+", " ", (text or "").strip())
    if len(normalized) <= limit:
        return normalized
    return normalized[: limit - 3].rstrip() + "..."


def _resolve_default_product(session_context: dict) -> Optional[str]:
    """
    Resolve a default product from session context:
    - Prefer last mentioned product
    - Else if exactly one baseline product exists, use it
    """
    if session_context.get("last_mentioned_product"):
        return session_context["last_mentioned_product"]
    baseline = session_context.get("baseline_product_names") or []
    if len(baseline) == 1:
        return baseline[0]
    return None


def _resolve_default_remedy(session_context: dict) -> Optional[str]:
    """
    Resolve a default remedy from session context:
    - Prefer last mentioned remedy
    - Else if exactly one baseline remedy exists, use it
    """
    if session_context.get("last_mentioned_remedy"):
        return session_context["last_mentioned_remedy"]
    baseline = session_context.get("baseline_remedy_names") or []
    if len(baseline) == 1:
        return baseline[0]
    return None


def _mentions_condition(question: str, session_context: dict) -> bool:
    """Detect if the user is referring to the health issue."""
    if _RE_CONDITION_WORDS.search(question or ""):
        return True
    health_issue_name = (session_context.get("health_issue_name") or "").strip()
    if health_issue_name and norm_text(health_issue_name) in norm_text(question or ""):
        return True
    return False


def _resolve_last_symptom_if_pronoun(question: str, session_context: dict, matched_symptom: Optional[str]) -> Optional[str]:
    """
    If user uses pronouns like "this symptom" and we have last_mentioned_symptom, backfill it.
    """
    if matched_symptom:
        return matched_symptom
    last_mentioned_symptom = session_context.get("last_mentioned_symptom")
    if not last_mentioned_symptom:
        return None
    if re.search(r"\b(this symptom|that symptom|the symptom|it)\b", question or "", re.IGNORECASE):
        return last_mentioned_symptom
    return None


def _resolve_last_product_or_remedy_from_focus(
    question: str,
    session_context: dict,
    product_name: Optional[str],
    remedy_name: Optional[str],
) -> tuple[Optional[str], Optional[str]]:
    """
    If user says "this/that/it" and no explicit entity name is found, resolve based on last focus.
    """
    has_product_reference = bool(RE_PRODUCT_REFERENCE.search(question or ""))
    has_remedy_reference = bool(RE_REMEDY_REFERENCE.search(question or ""))
    last_focus = (session_context.get("last_mentioned_focus") or "").lower()

    if (has_product_reference or " it " in f" {question.lower()} ") and not product_name and not remedy_name:
        if last_focus == "remedy" and _resolve_default_remedy(session_context):
            return None, _resolve_default_remedy(session_context)
        if last_focus == "product" and _resolve_default_product(session_context):
            return _resolve_default_product(session_context), None

    # If explicit references exist, but entity wasn't extracted, try defaults
    if has_product_reference and not product_name and not remedy_name:
        return _resolve_default_product(session_context), None
    if has_remedy_reference and not remedy_name and not product_name:
        return None, _resolve_default_remedy(session_context)

    return product_name, remedy_name


def _rule_based_route(user_question: str, session_context: dict) -> Optional[Dict[str, Any]]:
    """
    Deterministic fast path for common follow-up intents.
    Keeps routing stable when LLM confidence drops on pronouns/ingredient names.

    Emits NEW canonical route keys.
    """
    question = user_question or ""
    question_norm = norm_text(question)

    # Context pools
    baseline_products = session_context.get("baseline_product_names") or []
    symptom_targeted_products = session_context.get("symptom_targeted_product_names") or []
    all_product_names = list(dict.fromkeys([*baseline_products, *symptom_targeted_products]))

    baseline_remedies = session_context.get("baseline_remedy_names") or []

    # Symptoms that may appear
    related_symptoms = (
        session_context.get("related_symptom_names")
        or session_context.get("confirmed_symptom_names")
        or []
    )

    # Ingredients (two possible shapes appear in existing codebases; support both)
    ingredient_rows = session_context.get("ingredients") or []
    ingredient_names = session_context.get("ingredient_names") or []
    if ingredient_rows and not ingredient_names:
        ingredient_names = [row.get("name") for row in ingredient_rows if row.get("name")]

    # Match entities
    matched_symptom = find_best_name_match(question, related_symptoms)
    matched_symptom = _resolve_last_symptom_if_pronoun(question, session_context, matched_symptom)

    explicit_product_name = find_best_name_match(question, all_product_names)
    explicit_remedy_name = find_best_name_match(question, baseline_remedies)

    # Resolve product/remedy pronouns based on focus
    product_name = explicit_product_name
    remedy_name = explicit_remedy_name
    product_name, remedy_name = _resolve_last_product_or_remedy_from_focus(
        question, session_context, product_name, remedy_name
    )
    matched_food = find_best_name_match(question, food_names) if food_names else None

    # If user explicitly names a remedy, don't backfill product defaults for this turn
    if explicit_remedy_name and not explicit_product_name:
        product_name = None

    asks_condition_context = _mentions_condition(question, session_context)

    # ---------------------------------------------------------------------
    # 0) Reset
    # ---------------------------------------------------------------------
    if RE_RESET.search(question):
        return {"route": "reset_session", "params": {}, "confidence": "high"}

    # ---------------------------------------------------------------------
    # 1) Detailed overview vs overview (condition-level)
    # ---------------------------------------------------------------------
    # If they ask for "symptoms of the condition", handle that separately (Route 3 main)
    if RE_SYMPTOMS_LIST.search(question) and asks_condition_context:
        return {"route": "hi_symptoms_overview", "params": {}, "confidence": "high"}

    if RE_DETAILED.search(question) and asks_condition_context and not (product_name or remedy_name or matched_symptom):
        return {"route": "health_issue_detailed_overview", "params": {}, "confidence": "high"}

    if RE_OVERVIEW.search(question) and asks_condition_context and not (product_name or remedy_name or matched_symptom):
        return {"route": "health_issue_overview", "params": {}, "confidence": "high"}

    # ---------------------------------------------------------------------
    # 2) Ingredient drilldown (strong signal)
    # ---------------------------------------------------------------------
    matched_ingredient = find_best_name_match(question, ingredient_names) if ingredient_names else None

    # Ingredient list request: "what ingredients are in X"
    if RE_INGREDIENT_LIST.search(question) and product_name:
        return {
            "route": "product_ingredients_list",
            "params": {"product_name": product_name},
            "confidence": "high",
        }

    # Ingredient drilldown: needs product + ingredient; symptom optional
    # If symptom is present, choose symptom-context ingredient docs route
    if matched_ingredient and product_name and matched_symptom:
        return {
            "route": "hi_symptom_product_ingredient_docs",
            "params": {
                "symptom_name": matched_symptom,
                "product_name": product_name,
                "ingredient_name": matched_ingredient,
            },
            "confidence": "high",
        }

    if matched_ingredient and product_name:
        return {
            "route": "hi_product_ingredient_docs",
            "params": {
                "product_name": product_name,
                "ingredient_name": matched_ingredient,
                "symptom_name": matched_symptom,
            },
            "confidence": "high",
        }

    # Additional generic ingredient drilldown pattern (even if not in ingredient_names)
    # Let LLM handle if we can't match a known ingredient deterministically.

    # ---------------------------------------------------------------------
    # 3) Symptom-specific routes
    # ---------------------------------------------------------------------
    # "Why is symptom linked to condition"
    if matched_symptom and asks_condition_context and RE_RELATIONSHIP.search(question) and not (
        product_name or remedy_name or _RE_EXPLICIT_PRODUCT_WORDS.search(question) or _RE_EXPLICIT_REMEDY_WORDS.search(question)
    ):
        return {
            "route": "hi_symptom_relationship",
            "params": {"symptom_name": matched_symptom},
            "confidence": "high",
        }

    # Symptom + product relationship: "what product helps symptom" or "how does product help symptom"
    if matched_symptom and (product_name or _RE_EXPLICIT_PRODUCT_WORDS.search(question)) and (
        RE_RELATIONSHIP.search(question) or re.search(r"\b(recommend|use|take|best for)\b", question, re.IGNORECASE)
    ):
        # If product not known, still route to hi_symptom_product_relationship with symptom only
        params: Dict[str, Any] = {"symptom_name": matched_symptom}
        if product_name:
            params["product_name"] = product_name
        return {"route": "hi_symptom_product_relationship", "params": params, "confidence": "high"}

    # Symptom overview (no condition link asked)
    if matched_symptom and RE_OVERVIEW.search(question) and not asks_condition_context and not product_name and not remedy_name:
        return {"route": "symptom_overview", "params": {"symptom_name": matched_symptom}, "confidence": "high"}

    # ---------------------------------------------------------------------
    # 4) Product routes (condition context)
    # ---------------------------------------------------------------------
    # Product details: dosage/warnings/directions, etc.
    if RE_PRODUCT_DETAILS.search(question) and product_name:
        return {
            "route": "product_details",
            "params": {"product_name": product_name, "symptom_name": matched_symptom},
            "confidence": "high",
        }

    # Condition <-> product relationship
    if RE_RELATIONSHIP.search(question) and product_name and asks_condition_context:
        return {
            "route": "hi_product_relationship",
            "params": {"product_name": product_name},
            "confidence": "high",
        }

    # If user says "how does this product work" but doesn't explicitly mention condition,
    # we can still use HI<->Product if we have session condition (most follow-ups do).
    if RE_RELATIONSHIP.search(question) and product_name and not remedy_name and "work" in question_norm:
        return {
            "route": "hi_product_relationship",
            "params": {"product_name": product_name},
            "confidence": "medium",
        }

    # ---------------------------------------------------------------------
    # 5) Remedy routes (condition context)
    # ---------------------------------------------------------------------
    if remedy_name and RE_REMEDY_DETAILS.search(question):
        return {
            "route": "hi_remedy_instructions" if _RE_EXPLICIT_REMEDY_WORDS.search(question) else "remedy_details",
            "params": {"remedy_name": remedy_name},
            "confidence": "high",
        }

    if remedy_name and RE_RELATIONSHIP.search(question) and asks_condition_context:
        return {
            "route": "hi_remedy_relationship",
            "params": {"remedy_name": remedy_name},
            "confidence": "high",
        }
    
    # Foods that may appear (recommended to provide these in session_context later)
    food_names = session_context.get("food_names") or []
    if not food_names and session_context.get("foods"):
        # If you store foods as rows in context
        food_names = [f.get("name") for f in (session_context.get("foods") or []) if f.get("name")]

       # ---------------------------------------------------------------------
    # 6) Foods (Route #6)
    # ---------------------------------------------------------------------
    if RE_FOOD_REFERENCE.search(question):
        # Strong "why" question about a specific food
        if RE_FOOD_WHY.search(question) and matched_food:
            include_or_avoid = None
            if RE_FOODS_AVOID.search(question):
                include_or_avoid = "avoid"
            elif RE_FOODS_INCLUDE.search(question):
                include_or_avoid = "include"

            return {
                "route": "hi_food_relationship",
                "params": {"food_name": matched_food, "include_or_avoid": include_or_avoid},
                "confidence": "high",
            }

        # List intents: include vs avoid
        if RE_FOODS_AVOID.search(question) and not RE_FOODS_INCLUDE.search(question):
            return {"route": "hi_food_avoid_overview", "params": {}, "confidence": "high"}

        if RE_FOODS_INCLUDE.search(question) and not RE_FOODS_AVOID.search(question):
            return {"route": "hi_food_include_overview", "params": {}, "confidence": "high"}

        # Broad diet question (main foods route)
        include_or_avoid = None
        if RE_FOODS_AVOID.search(question) and not RE_FOODS_INCLUDE.search(question):
            include_or_avoid = "avoid"
        elif RE_FOODS_INCLUDE.search(question) and not RE_FOODS_AVOID.search(question):
            include_or_avoid = "include"

        return {"route": "hi_foods_overview", "params": {"include_or_avoid": include_or_avoid}, "confidence": "high"}

    # Confirmed symptoms list
    if re.search(r"\b(what symptoms|my symptoms|which symptoms|list symptoms)\b", question, re.IGNORECASE):
        return {"route": "confirmed_symptoms_list", "params": {}, "confidence": "high"}

    return None


def route_question(user_question: str, session_context: dict) -> dict:
    """
    Use rule-based router (optional) and then LLM to determine which route to use.

    Returns:
        {
            "route": "route_name",
            "params": {"param_name": "value", ...},
            "confidence": "high" | "medium" | "low"
        }
    """
    # Optional deterministic fast path (disabled by default).
    if USE_RULE_BASED_ROUTER:
        rule_match = _rule_based_route(user_question, session_context)
        if rule_match:
            rule_match["route"] = normalize_route_name(rule_match.get("route", "unknown"))
            logger.info(
                "Rule Router: route=%s confidence=%s question=%s params=%s",
                rule_match.get("route"),
                rule_match.get("confidence"),
                _question_log_snippet(user_question),
                rule_match.get("params", {}),
            )
            return rule_match

    # Build context summary for LLM
    health_issue_name = session_context.get("health_issue_name", "unknown condition")
    confirmed_symptom_names = session_context.get("confirmed_symptom_names", [])
    related_symptom_names = session_context.get("related_symptom_names", [])
    baseline_product_names = session_context.get("baseline_product_names", [])
    symptom_targeted_product_names = session_context.get("symptom_targeted_product_names", [])
    all_product_names = list(dict.fromkeys([*baseline_product_names, *symptom_targeted_product_names]))
    baseline_remedy_names = session_context.get("baseline_remedy_names", [])

    # Ingredients (support both styles)
    ingredient_names = session_context.get("ingredient_names", [])
    if not ingredient_names and session_context.get("ingredients"):
        ingredient_names = [r.get("name") for r in (session_context.get("ingredients") or []) if r.get("name")]

    last_mentioned_product = session_context.get("last_mentioned_product", "")
    last_mentioned_ingredient = session_context.get("last_mentioned_ingredient", "")
    last_mentioned_remedy = session_context.get("last_mentioned_remedy", "")
    last_mentioned_symptom = session_context.get("last_mentioned_symptom", "")
    last_mentioned_focus = session_context.get("last_mentioned_focus", "")

    context_summary = f"""
Current session context:
- Health condition: {health_issue_name}
- Confirmed symptoms: {', '.join(confirmed_symptom_names) if confirmed_symptom_names else 'none yet'}
- Related symptoms for this condition: {', '.join(related_symptom_names[:15]) if related_symptom_names else 'none'}
- Baseline products: {', '.join(baseline_product_names) if baseline_product_names else 'none'}
- Symptom-targeted products: {', '.join(symptom_targeted_product_names) if symptom_targeted_product_names else 'none'}
- All product names available: {', '.join(all_product_names) if all_product_names else 'none'}
- Baseline remedies: {', '.join(baseline_remedy_names) if baseline_remedy_names else 'none'}
- Foods available: {', '.join((session_context.get("food_names") or [])[:20]) if session_context.get("food_names") else 'none'}
- Product ingredients available: {', '.join(ingredient_names[:10]) if ingredient_names else 'none'}
- Last mentioned product: {last_mentioned_product or 'none'}
- Last mentioned ingredient: {last_mentioned_ingredient or 'none'}
- Last mentioned remedy: {last_mentioned_remedy or 'none'}
- Last mentioned symptom: {last_mentioned_symptom or 'none'}
- Last mentioned focus: {last_mentioned_focus or 'none'}
"""

    routes_prompt = build_route_prompt()

    system_prompt = f"""You are a routing assistant. Your job is to analyze the user's question and determine which data route to use.

AVAILABLE ROUTES:
{routes_prompt}

{context_summary}

INSTRUCTIONS:
1. Analyze the user's question.
2. Match it to the most appropriate route (choose ONE).
3. Extract any required parameters from the question.
4. Resolve pronouns ("it", "this product", "the remedy") using session context:
   - product: last_mentioned_product OR a baseline product if only one exists
   - remedy: last_mentioned_remedy OR a baseline remedy if only one exists
   - symptom: last_mentioned_symptom when user says "this symptom"
5. If the user asks for "overview" -> health_issue_overview
6. If the user asks for "detailed/deep dive" -> health_issue_detailed_overview
7. If the user asks about symptoms of the condition -> hi_symptoms_overview
8. If user asks why symptom is linked to condition -> hi_symptom_relationship
9. If user asks which product helps a symptom in the condition context -> hi_symptom_product_relationship
10. If user asks about a specific ingredient in a product:
   - If symptom context is present -> hi_symptom_product_ingredient_docs
   - Else -> hi_product_ingredient_docs
11. If user asks why a product is relevant to the condition -> hi_product_relationship
12. If user asks why a remedy is relevant -> hi_remedy_relationship
13. If user asks how to do a remedy -> hi_remedy_instructions
14. Return JSON only (no markdown).
15. If user asks about foods/diet for the condition (broad) -> hi_foods_overview
16. If user asks foods to eat/include -> hi_food_include_overview
17. If user asks foods to avoid -> hi_food_avoid_overview
18. If user asks why a specific food is beneficial/should be avoided -> hi_food_relationship (extract food_name)

IMPORTANT:
- If user says "baseline product", resolve from baseline list.
- If user says "the condition" or "my condition", it refers to: {health_issue_name}
- If user asks "how does it work" after discussing a product, assume they mean: {last_mentioned_product or (baseline_product_names[0] if baseline_product_names else 'unknown')}
- If user asks about "this remedy/it" after remedy discussion, assume remedy: {last_mentioned_remedy or (baseline_remedy_names[0] if baseline_remedy_names else 'unknown')}

Return ONLY valid JSON in this format:
{{"route": "route_name", "params": {{"param_name": "value"}}, "confidence": "high|medium|low"}}
"""

    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            temperature=0,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f'Route this question: "{user_question}"'},
            ],
        )

        result_text = response.choices[0].message.content.strip()

        # Clean up potential markdown formatting
        if result_text.startswith("```"):
            # split on fences, keep inner
            parts = result_text.split("```")
            if len(parts) >= 2:
                result_text = parts[1]
            result_text = result_text.strip()
            if result_text.startswith("json"):
                result_text = result_text[4:].strip()

        result = json.loads(result_text)

        normalized_route = normalize_route_name(result.get("route", "unknown"))
        if normalized_route not in AVAILABLE_ROUTES and normalized_route != "unknown":
            normalized_route = "unknown"
        result["route"] = normalized_route

        # Ensure params exists
        if "params" not in result or result["params"] is None:
            result["params"] = {}

        logger.info(
            "LLM Router: route=%s confidence=%s question=%s params=%s",
            result.get("route"),
            result.get("confidence"),
            _question_log_snippet(user_question),
            result.get("params", {}),
        )
        return result

    except Exception as e:
        logger.error("LLM routing failed: %s", e)
        return {"route": "unknown", "params": {}, "confidence": "low"}
