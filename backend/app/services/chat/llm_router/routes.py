# backend/app/services/chat/llm_router/routes.py
"""
Route definitions and regex patterns for the LLM router.

Updated to match the Follow-Up Routing Plan:
1) Health Issue Overview (main)
2) Health Issue Detailed Overview (main)
3) Health Issue <-> Symptoms (main + subroutes)
4) Health Issue <-> Product (main + subroutes)
5) Health Issue <-> Remedy (main + subroutes)
6) Health Issue <-> Foods (main + subroutes)

Notes:
- We keep legacy keys for backwards compatibility via ROUTE_ALIASES.
- The router can still accept old route names emitted by older prompts/models.
"""

from __future__ import annotations
import re

# =============================================================================
# ROUTE DEFINITIONS - The "map" we give to the LLM
# =============================================================================
# Canonical route keys used by the follow-up rules.
# Legacy keys are still accepted via ROUTE_ALIASES.
AVAILABLE_ROUTES = {
    # -------------------------------------------------------------------------
    # 1) Health Issue Overview (main route)
    # -------------------------------------------------------------------------
    "health_issue_overview": {
        "description": (
            "Health Issue Overview (basic). Use for 'what is this condition' / summary / quick explanation. "
            "Should be concise, practical, and include relevant red-flag advice if applicable."
        ),
        "requires": [],
        "example_questions": [
            "What is diabetes type 2?",
            "Tell me about my condition",
            "Give me a quick overview of gastritis",
        ],
    },

    # -------------------------------------------------------------------------
    # 2) Health Issue Detailed Overview (main route)
    # -------------------------------------------------------------------------
    "health_issue_detailed_overview": {
        "description": (
            "Health Issue Detailed Overview (deep dive). Use for 'in depth', mechanisms, diagnostics, stages, "
            "and detailed educational content."
        ),
        "requires": [],
        "example_questions": [
            "Explain diabetes in detail",
            "Give me a deep dive on hypertension",
            "How does gastritis happen biologically?",
        ],
    },

    # -------------------------------------------------------------------------
    # 3) Health Issue <-> Symptoms (main route + sub routes)
    # -------------------------------------------------------------------------
    "hi_symptoms_overview": {
        "description": (
            "Health Issue <-> Symptoms (main). Lists and explains symptom relevance for this condition. "
            "Use when user asks about symptoms broadly: signs, what to look for, which symptoms are related."
        ),
        "requires": [],
        "example_questions": [
            "What symptoms are related to diabetes?",
            "What signs should I watch for?",
            "What are common symptoms of gastritis?",
        ],
    },
    "hi_symptom_relationship": {
        "description": (
            "Health Issue <-> Symptom Relational Overview (sub). Explains WHY a specific symptom is linked "
            "to the user's health condition, using HI<->Symptom link documentation."
        ),
        "requires": ["symptom_name"],
        "example_questions": [
            "Why is neuropathy linked with diabetes?",
            "How is nausea related to gastritis?",
            "What's the connection between fatigue and diabetes?",
        ],
    },
    "hi_symptom_product_relationship": {
        "description": (
            "Health Issue <-> Symptom -> Product Relational Overview (sub). Use when user asks which product "
            "helps a specific symptom in the condition context, or why a product is recommended for that symptom."
        ),
        "requires": ["symptom_name"],
        "optional": ["product_name"],
        "example_questions": [
            "What should I use for nausea with gastritis?",
            "Which product helps cold hands and feet in diabetes?",
            "Why is this product suggested for my fatigue?",
        ],
    },
    "hi_symptom_product_ingredient_docs": {
        "description": (
            "Health Issue <-> Symptom -> Product -> Ingredient Docs (sub). Use for ingredient-level drilldown "
            "within symptom+condition context (per-ingredient documentation chunks)."
        ),
        "requires": ["symptom_name", "product_name", "ingredient_name"],
        "example_questions": [
            "For diabetes and neuropathy, how does alpha lipoic acid help in this product?",
            "In this product for nausea, what does ginger do?",
            "Tell me about Chromium in the product for my symptom",
        ],
    },

    # -------------------------------------------------------------------------
    # 4) Health Issue <-> Product (main route + sub routes)
    # -------------------------------------------------------------------------
    "hi_product_relationship": {
        "description": (
            "Health Issue <-> Product Relational Overview (main). Explains why a specific product is relevant "
            "to the health issue (baseline HI product docs + any condition-context dosage overrides)."
        ),
        "requires": ["product_name"],
        "example_questions": [
            "How does Blood Sugar Balance help with diabetes?",
            "Why is this product recommended for my condition?",
            "How does this supplement relate to gastritis?",
        ],
    },
    "hi_product_ingredient_docs": {
        "description": (
            "Health Issue <-> Product -> Ingredient Docs (sub). Ingredient-level drilldown anchored from "
            "product-first questions (baseline ingredient chunks first; fallback to symptom-context chunks)."
        ),
        "requires": ["product_name", "ingredient_name"],
        "optional": ["symptom_name"],
        "example_questions": [
            "How does Berberine help in this product for diabetes?",
            "Tell me about Cinnamon in the product",
            "Does ginger in this product matter for my nausea?",
        ],
    },

    # -------------------------------------------------------------------------
    # 5) Health Issue <-> Remedy (main route + sub routes)
    # -------------------------------------------------------------------------
    "hi_remedy_relationship": {
        "description": (
            "Health Issue <-> Remedy Relational (main). Explains why a specific remedy is recommended "
            "for the health issue (baseline remedy docs + symptom-context remedy docs if needed)."
        ),
        "requires": ["remedy_name"],
        "example_questions": [
            "Why is cinnamon tea recommended for diabetes?",
            "How does rest help with my condition?",
            "Why is hydration recommended for gastritis?",
        ],
    },
    "hi_remedy_instructions": {
        "description": (
            "Health Issue <-> Remedy Instructions (sub). Returns step-by-step usage for a remedy: "
            "instructions, duration, dosage amount (if any), and warnings."
        ),
        "requires": ["remedy_name"],
        "optional": ["fields"],
        "example_questions": [
            "How do I do steam inhalation?",
            "Give me instructions for hydration",
            "How long should I do this remedy?",
        ],
    },

       # -------------------------------------------------------------------------
    # 6) Health Issue <-> Foods (main route + sub routes)
    # -------------------------------------------------------------------------
    "hi_foods_overview": {
        "description": (
            "Health Issue <-> Foods (main). Use when the user asks broadly about diet/foods for the condition. "
            "This can return both 'foods to add' and 'foods to avoid', or ask a brief clarifying question if needed."
        ),
        "requires": [],
        "optional": ["include_or_avoid"],
        "example_questions": [
            "What foods should I eat for this condition?",
            "What should my diet be?",
            "Which foods are good or bad for my condition?",
        ],
    },
    "hi_food_include_overview": {
        "description": (
            "Health Issue <-> Foods to add (sub). Returns foods to INCLUDE for the health issue using "
            "HI<->Food relationship links (relationship_type='include'), ordered by priority with rationale."
        ),
        "requires": [],
        "example_questions": [
            "What foods should I eat?",
            "Foods to add",
            "What should I include in my diet?",
        ],
    },
    "hi_food_avoid_overview": {
        "description": (
            "Health Issue <-> Foods to avoid (sub). Returns foods to AVOID for the health issue using "
            "HI<->Food relationship links (relationship_type='avoid'), ordered by priority with rationale."
        ),
        "requires": [],
        "example_questions": [
            "What foods should I avoid?",
            "Foods to avoid",
            "What should I not eat?",
        ],
    },
    "hi_food_relationship": {
        "description": (
            "Health Issue <-> Food Relational (sub). Use when user asks why a specific food is beneficial "
            "or why it should be avoided for this health issue. Must use HI<->Food link docs/reason when available."
        ),
        "requires": ["food_name"],
        "optional": ["include_or_avoid"],
        "example_questions": [
            "Why is oatmeal beneficial for my condition?",
            "Why should I avoid fried foods?",
            "Is banana good for me? Why?",
        ],
    },

    # -------------------------------------------------------------------------
    # Supporting / common routes
    # -------------------------------------------------------------------------
    "symptom_overview": {
        "description": (
            "Get basic + detailed information about a symptom. Use when user asks 'what is [symptom]' "
            "without explicitly asking product/remedy linkage."
        ),
        "requires": ["symptom_name"],
        "example_questions": [
            "What is neuropathy?",
            "Tell me about blurred vision",
            "What does inflammation mean?",
        ],
    },
    "product_details": {
        "description": (
            "Get specific details about a product: dosage, warnings, ingredients, duration, directions. "
            "Use when user asks about product attributes rather than relationship context."
        ),
        "requires": ["product_name"],
        "optional": ["fields"],
        "example_questions": [
            "What is the dosage of Blood Sugar Balance?",
            "Are there any warnings for this product?",
            "How long should I take it?",
        ],
    },
    "product_ingredients_list": {
        "description": (
            "List all ingredients in a product (and optionally brief notes). Use when user asks "
            "'what ingredients are in the product' without asking per-ingredient deep dive."
        ),
        "requires": ["product_name"],
        "example_questions": [
            "What ingredients are in Blood Sugar Balance?",
            "List the ingredients",
            "What's in this product?",
        ],
    },
    "remedy_details": {
        "description": (
            "Get specific details about a remedy: instructions, duration, warnings. "
            "Use when user asks remedy attributes rather than condition relationship."
        ),
        "requires": ["remedy_name"],
        "optional": ["fields"],
        "example_questions": [
            "What are the warnings for this remedy?",
            "How long should I do this remedy?",
            "What are the instructions?",
        ],
    },
    "confirmed_symptoms_list": {
        "description": "List the symptoms the user has confirmed during the assessment/session.",
        "requires": [],
        "example_questions": [
            "What symptoms did I confirm?",
            "Which symptoms do I have?",
            "List my symptoms",
        ],
    },
    "red_flags": {
        "description": (
            "Show warning signs that require medical attention. Use for 'when to see a doctor', "
            "danger signs, emergencies."
        ),
        "requires": [],
        "example_questions": [
            "When should I see a doctor?",
            "What are the danger signs?",
            "What's a medical emergency?",
        ],
    },

    # Legacy-friendly diet route (kept) — normalized via ROUTE_ALIASES below.
    "food_recommendations": {
        "description": (
            "LEGACY: Get foods to eat/avoid from HI<->Food relationship links, including include/avoid rationale. "
            "Prefer hi_foods_overview / hi_foods_include_relationship / hi_foods_avoid_relationship."
        ),
        "requires": [],
        "optional": ["include_or_avoid"],
        "example_questions": [
            "What foods should I eat?",
            "What foods should I avoid?",
            "What diet do you recommend?",
        ],
    },

    "reset_session": {
        "description": "User wants to start over or reset the conversation/session.",
        "requires": [],
        "example_questions": [
            "Reset",
            "Start over",
            "New consultation",
        ],
    },
    "unknown": {
        "description": "Use this if the question doesn't match any other route or is unclear.",
        "requires": [],
        "example_questions": [],
    },
}


# Legacy route names still accepted by fetchers/formatters/router.
ROUTE_ALIASES = {
    # Old umbrella overview
    "condition_overview": "health_issue_overview",
    "health_issue_symptoms": "hi_symptoms_overview",
    # Old relationship keys
    "symptom_disease_relationship": "hi_symptom_relationship",
    "product_disease_relationship": "hi_product_relationship",
    "product_symptom_relationship": "hi_symptom_product_relationship",
    # Old formulation-focused name
    "hi_product_formulation": "hi_product_relationship",
    # Old remedy names
    "remedy_disease_relationship": "hi_remedy_relationship",
    "remedy_symptom_relationship": "hi_remedy_relationship",
    # Old foods name -> new main foods route
    "food_recommendations": "hi_foods_overview",
}


def normalize_route_name(route_name: str) -> str:
    """Normalize legacy route names to canonical route names."""
    return ROUTE_ALIASES.get((route_name or "").strip(), (route_name or "").strip())


# =============================================================================
# REGEX PATTERNS for rule-based routing
# =============================================================================

# Generic "relationship" language (why/how linked)
RE_RELATIONSHIP = re.compile(
    r"\b(how does|how do|how is|why|linked|related|relationship|connection|connects?|associate(d)?|"
    r"to do with|have to do with|got to do with|relevant to)\b",
    re.IGNORECASE,
)

# "Overview" language
RE_OVERVIEW = re.compile(
    r"\b(what is|overview|summary|explain|tell me about|define|meaning of)\b",
    re.IGNORECASE,
)

# "Detailed overview" language
RE_DETAILED = re.compile(
    r"\b(detailed|in depth|deep dive|mechanism|pathophysiology|how it works|stages|diagnos(is|tic)|"
    r"complications|differential|clinical)\b",
    re.IGNORECASE,
)

# Symptom list language
RE_SYMPTOMS_LIST = re.compile(
    r"\b(symptoms?|signs?|what should i watch for|what do i feel|how do i know)\b",
    re.IGNORECASE,
)
# Food reference language
RE_FOOD_REFERENCE = re.compile(
    r"\b(food|foods|diet|meal|eat|eating|nutrition|grocery|fruit|vegetable|veg|meat|fish|chicken|"
    r"rice|bread|milk|yogurt|oats|oatmeal|banana|apple|sugar|salt|fried)\b",
    re.IGNORECASE,
)

RE_FOODS_INCLUDE = re.compile(
    r"\b(foods? to (add|include)|what should i eat|good foods?|recommended foods?|diet to follow|"
    r"what can i eat|safe to eat|best foods?)\b",
    re.IGNORECASE,
)

RE_FOODS_AVOID = re.compile(
    r"\b(foods? to avoid|what should i not eat|avoid eating|bad foods?|restricted foods?|"
    r"what to stop eating|not recommended foods?)\b",
    re.IGNORECASE,
)

RE_FOOD_WHY = re.compile(
    r"\b(why|beneficial|good for|bad for|harmful|avoid|should i avoid|should i eat|"
    r"is (this|it) good|is (this|it) bad)\b",
    re.IGNORECASE,
)

# Ingredients (list + drilldown)
RE_INGREDIENT_LIST = re.compile(
    r"\b(ingredients?|composition|contents|active ingredients?|what's in|what is in)\b",
    re.IGNORECASE,
)

RE_INGREDIENT_DRILLDOWN = re.compile(
    r"\b(how does|what does|tell me about|benefit of|role of)\b.*\b(ingredient|berberine|chromium|"
    r"cinnamon|ginger|magnesium|zinc|vitamin|probiotic|omega)\b",
    re.IGNORECASE,
)

# Product details
RE_PRODUCT_DETAILS = re.compile(
    r"\b(dosage|dose|how much|how many|caps(ules)?|tablets?|duration|how long|warnings?|"
    r"side effects?|directions?|how to use|recommended dosage)\b",
    re.IGNORECASE,
)

RE_PRODUCT_REFERENCE = re.compile(
    r"\b(baseline product|the product|this product|that product|recommended product|supplement|capsules?)\b",
    re.IGNORECASE,
)

# Remedy details/instructions
RE_REMEDY_REFERENCE = re.compile(
    r"\b(baseline remedy|the remedy|this remedy|that remedy|recommended remedy|home remedy|remedy)\b",
    re.IGNORECASE,
)

RE_REMEDY_DETAILS = re.compile(
    r"\b(instructions?|how to do|how to use|steps?|how long|duration|warnings?|side effects?|dosage)\b",
    re.IGNORECASE,
)

# Reset language
RE_RESET = re.compile(
    r"\b(reset|start over|restart|new consultation|clear session)\b",
    re.IGNORECASE,
)


def build_route_prompt() -> str:
    """Build the routing prompt with all available routes."""
    routes_text = []
    for route_name, route_info in AVAILABLE_ROUTES.items():
        routes_text.append(
            f"""
Route: {route_name}
Description: {route_info['description']}
Required params: {route_info.get('requires', [])}
Optional params: {route_info.get('optional', [])}
Example questions: {route_info.get('example_questions', [])}
""".strip()
        )
    return "\n\n".join(routes_text)
