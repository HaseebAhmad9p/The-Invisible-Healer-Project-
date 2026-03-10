# backend/app/services/chat/llm_router/fetchers.py
"""
Data fetchers for each route. These functions retrieve data from the orchestrator.

UPDATED for your Follow_UP Routing Plan:

Branches (canonical routes we now support):
1) health_issue_overview (main)
2) health_issue_detailed_overview (main)
3) health_issue_symptoms (main):
   i)  hi_symptom_relationship (sub)
   ii) hi_symptom_product_relationship (sub)
   iii)hi_symptom_product_ingredient_docs (sub)
4) health_issue_product (main):
   i)  hi_product_relationship (sub)
   ii) hi_product_ingredient_docs (sub)
5) health_issue_remedy (main):
   i)  hi_remedy_relationship (sub)
   ii) hi_remedy_instructions (sub)
6) health_issue_foods (main):
   i)  hi_food_include_overview (sub)
   ii) hi_food_avoid_overview (sub)
   iii) hi_food_relationship (sub)

Backwards compatibility:
- existing old routes still work (baseline_products, product_details, etc.)
- normalize_route_name() is still used (routes.py aliases handle legacy)

NOTE:
- This file assumes orchestrator datasets:
  products, symptoms, remedies, red_flags, foods,
  disease_symptoms, health_issue_foods
- And that session["health_issue"] contains baseline_product_docs/baseline_remedy_docs
"""

from __future__ import annotations

import logging
from typing import Optional

from ....orchestrator import get_orchestrator
from .routes import normalize_route_name
from .utils import (
    norm_text,
    find_item_by_name,
    find_symptom_by_name,
    has_meaningful_text,
    summarize_text,
)

logger = logging.getLogger(__name__)

# =============================================================================
# DATA ACCESS HELPERS
# =============================================================================

def _get_dataset(table: str) -> list[dict]:
    """Get a dataset from the orchestrator."""
    orchestrator = get_orchestrator()
    return orchestrator.get_dataset(table) or []


def _fetch_by_ids(table: str, ids: list[str]) -> list[dict]:
    """Fetch items from a dataset by their IDs."""
    if not ids:
        return []
    dataset = _get_dataset(table)
    wanted = set(ids)
    return [item for item in dataset if item.get("id") in wanted]


def _find_food_by_name(food_name: str, foods: list[dict]) -> Optional[dict]:
    """Find a food by name or aliases (case-insensitive)."""
    if not food_name:
        return None

    # First try generic name match
    found = find_item_by_name(food_name, foods)
    if found:
        return found

    q = norm_text(food_name)
    for f in foods:
        name = norm_text(f.get("name") or "")
        if name and (q in name or name in q):
            return f

        aliases = f.get("aliases") or []
        for a in aliases:
            a_norm = norm_text(a or "")
            if a_norm and (q == a_norm or q in a_norm or a_norm in q):
                return f
    return None


# =============================================================================
# ROUTE DISPATCH
# =============================================================================

def fetch_route_data(route: str, params: dict, session: dict) -> dict:
    """
    Fetch data for a specific route.

    Returns:
        {
            "success": True/False,
            "data": {...},
            "error": "error message if failed"
        }
    """
    try:
        canonical_route = normalize_route_name(route)

        # ---------------------------------------------------------------------
        # NEW plan routes
        # ---------------------------------------------------------------------
        if canonical_route == "health_issue_overview":
            return _fetch_health_issue_overview(session)

        if canonical_route == "health_issue_detailed_overview":
            return _fetch_health_issue_detailed_overview(session)

        if canonical_route in {"hi_symptoms_overview", "health_issue_symptoms"}:
            return _fetch_hi_symptoms_overview(session)

        if canonical_route == "hi_symptom_relationship":
            return _fetch_symptom_disease_relationship(params, session)

        if canonical_route in {"hi_symptom_product_relationship"}:
            return _fetch_hi_symptom_product_relationship(params, session)

        if canonical_route in {"hi_symptom_product_ingredient_docs"}:
            return _fetch_hi_symptom_product_ingredient_docs(params, session)

        if canonical_route in {"hi_product_relationship"}:
            return _fetch_hi_product_relationship(params, session)

        if canonical_route in {"hi_product_ingredient_docs"}:
            return _fetch_hi_product_ingredient_docs(params, session)

        if canonical_route in {"hi_remedy_relationship"}:
            return _fetch_hi_remedy_relationship(params, session)

        if canonical_route in {"hi_remedy_instructions"}:
            return _fetch_hi_remedy_instructions(params, session)

        # ---------------------------------------------------------------------
        # 6) Foods (NEW plan routes)
        # ---------------------------------------------------------------------
        if canonical_route == "hi_foods_overview":
            return _fetch_hi_foods_overview(params, session)

        if canonical_route == "hi_food_include_overview":
            return _fetch_hi_food_include_overview(session)

        if canonical_route == "hi_food_avoid_overview":
            return _fetch_hi_food_avoid_overview(session)

        if canonical_route == "hi_food_relationship":
            return _fetch_hi_food_relationship(params, session)

        # ---------------------------------------------------------------------
        # LEGACY routes (kept for compatibility with existing UI / prompts)
        # ---------------------------------------------------------------------
        if canonical_route in {"symptom_disease_relationship"}:
            return _fetch_symptom_disease_relationship(params, session)

        if canonical_route in {"hi_product_formulation", "product_disease_relationship"}:
            # kept old behavior
            return _fetch_product_disease_relationship(params, session)

        if canonical_route == "baseline_products":
            return _fetch_baseline_products(session)

        if canonical_route == "baseline_remedies":
            return _fetch_baseline_remedies(session)

        if canonical_route == "product_details":
            return _fetch_product_details(params, session)

        if canonical_route == "product_ingredients_list":
            return _fetch_product_ingredients_list(params, session)

        if canonical_route == "specific_ingredient_benefit":
            # kept old behavior (works for both HI and symptom chains)
            return _fetch_specific_ingredient_benefit(params, session)

        if canonical_route in {"symptom_product_direct", "hi_symptom_rec_products", "product_symptom_relationship"}:
            return _fetch_product_symptom_relationship(params, session)

        if canonical_route == "remedy_disease_relationship":
            return _fetch_remedy_disease_relationship(params, session)

        if canonical_route == "remedy_symptom_relationship":
            return _fetch_remedy_symptom_relationship(params, session)

        if canonical_route == "remedy_details":
            return _fetch_remedy_details(params, session)

        if canonical_route in {"condition_overview"}:
            # legacy alias
            return _fetch_health_issue_overview(session)

        if canonical_route == "symptom_overview":
            return _fetch_symptom_overview(params, session)

        if canonical_route == "confirmed_symptoms_list":
            return _fetch_confirmed_symptoms(session)

        if canonical_route == "red_flags":
            return _fetch_red_flags(session)

        if canonical_route == "food_recommendations":
            return _fetch_food_recommendations(params, session)

        if canonical_route == "reset_session":
            return {"success": True, "data": {"action": "reset"}}

        return {"success": False, "error": "Unknown route"}

    except Exception as e:
        logger.error(f"Error fetching route {route}: {e}")
        return {"success": False, "error": str(e)}


# =============================================================================
# NEW PLAN FETCHERS
# =============================================================================

def _fetch_health_issue_overview(session: dict) -> dict:
    """(1) Health Issue Overview (main)."""
    health_issue = session.get("health_issue") or {}
    return {
        "success": True,
        "data": {
            "name": health_issue.get("name"),
            "id": health_issue.get("id"),
            "overview": health_issue.get("overview"),
            "basic_overview": health_issue.get("overview"),
            "severity": health_issue.get("severity_class"),
            "content": health_issue.get("content_text") or health_issue.get("content_html"),
            "detailed_overview": health_issue.get("content_text") or health_issue.get("content_html"),
        },
    }


def _fetch_health_issue_detailed_overview(session: dict) -> dict:
    """(2) Health Issue Detailed Overview (main)."""
    health_issue = session.get("health_issue") or {}
    # Prefer full content fields; include overview as optional preface
    return {
        "success": True,
        "data": {
            "name": health_issue.get("name"),
            "id": health_issue.get("id"),
            "overview": health_issue.get("overview"),
            "content": health_issue.get("content_text") or health_issue.get("content_html"),
            "content_text": health_issue.get("content_text"),
            "content_html": health_issue.get("content_html"),
            "why_do_i_have_text": health_issue.get("why_do_i_have_text"),
            "why_do_i_have_html": health_issue.get("why_do_i_have_html"),
            "category_doc_text": health_issue.get("category_doc_text"),
            "category_doc_html": health_issue.get("category_doc_html"),
        },
    }


def _fetch_hi_symptoms_overview(session: dict) -> dict:
    """(3) Health Issue <-> Symptoms (main): list symptoms linked to this HI (from disease_symptoms)."""
    health_issue = session.get("health_issue") or {}
    disease_id = health_issue.get("id")
    if not disease_id:
        return {"success": False, "error": "Missing health issue in session"}

    symptoms = _get_dataset("symptoms")
    symptom_map = {s.get("id"): s for s in symptoms if s.get("id")}

    disease_symptoms = _get_dataset("disease_symptoms")
    rows = [ds for ds in disease_symptoms if ds.get("disease_id") == disease_id]

    result_symptoms: list[dict] = []
    for link in rows:
        sid = link.get("symptom_id")
        s = symptom_map.get(sid) or {}
        result_symptoms.append(
            {
                "id": sid,
                "name": s.get("name") or sid,
                "weight": link.get("weight"),
                "is_hallmark": bool(link.get("is_hallmark")),
                "typical": link.get("typical"),
                "relationship_doc": link.get("doc_hi_sym_text") or link.get("doc_hi_sym_html"),
                "questions": link.get("questions") or [],
            }
        )

    # Try to keep stable order: hallmark first then weight desc then name.
    def _sort_key(x: dict):
        hallmark = 0 if x.get("is_hallmark") else 1
        weight = x.get("weight")
        try:
            w = float(weight) if weight is not None else -1.0
        except Exception:
            w = -1.0
        return (hallmark, -w, (x.get("name") or "").lower())

    result_symptoms.sort(key=_sort_key)

    return {
        "success": True,
        "data": {
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": disease_id,
            "symptoms": result_symptoms,
        },
    }


def _fetch_hi_symptom_product_relationship(params: dict, session: dict) -> dict:
    """
    (3.ii) HI <-> Symptom -> Product relational overview.

    This is the "symptom context" product explanation:
    - prioritize HI->Symptom->Product ingredient docs + dosage (disease_symptoms.doc_ingredient_chunks)
    - fallback to symptom.linked_products if present
    - can return multiple candidate products for the symptom
    """
    # Reuse your existing robust function, but keep route semantics.
    # It already implements disambiguation and dosage priority.
    return _fetch_product_symptom_relationship(params, session)


def _fetch_hi_symptom_product_ingredient_docs(params: dict, session: dict) -> dict:
    """
    (3.iii) HI <-> Symptom -> Product -> Ingredient doc per ingredient.

    Required: ingredient_name, symptom_name, product_name (can be "baseline product").
    We will prefer HI->Symptom->Product ingredient doc chunks.
    """
    ingredient_name = (params.get("ingredient_name") or "").strip()
    symptom_name = (params.get("symptom_name") or "").strip()
    product_name = (params.get("product_name") or "").strip()

    if not ingredient_name:
        return {"success": False, "error": "Missing ingredient_name"}
    if not symptom_name:
        return {"success": False, "error": "Missing symptom_name"}

    health_issue = session.get("health_issue") or {}
    disease_id = health_issue.get("id")
    if not disease_id:
        return {"success": False, "error": "Missing health issue in session"}

    symptoms = _get_dataset("symptoms")
    symptom = find_item_by_name(symptom_name, symptoms) or find_symptom_by_name(symptom_name, symptoms)
    if not symptom:
        return {"success": False, "error": f"Symptom '{symptom_name}' not found"}

    all_products = _get_dataset("products")
    target_products: list[dict] = []
    if not product_name or product_name.lower() in {"baseline product", "the product", "recommended product"}:
        # Search across all products referenced in this symptom link (HI->Symptom->Product chunks)
        target_products = all_products
    else:
        prod = find_item_by_name(product_name, all_products)
        if not prod:
            return {"success": False, "error": f"Product '{product_name}' not found"}
        target_products = [prod]

    ingredient_query_norm = norm_text(ingredient_name)

    def _ingredient_matches(candidate: str) -> bool:
        c = norm_text(candidate or "")
        if not c or not ingredient_query_norm:
            return False
        return ingredient_query_norm in c or c in ingredient_query_norm

    disease_symptoms = _get_dataset("disease_symptoms")
    link = next(
        (
            ds for ds in disease_symptoms
            if ds.get("disease_id") == disease_id and ds.get("symptom_id") == symptom.get("id")
        ),
        None,
    )
    if not link:
        return {"success": False, "error": f"No HI<->Symptom link found for symptom '{symptom.get('name')}'"}

    # Try to find ingredient doc in HI->Symptom->Product chunks first
    for product_chunk in link.get("doc_ingredient_chunks") or []:
        pid = product_chunk.get("product_id")
        product = next((p for p in target_products if p.get("id") == pid), None)
        if not product:
            continue
        for ing in product_chunk.get("ingredients") or []:
            if not _ingredient_matches(ing.get("ingredient")):
                continue
            doc = ing.get("doc_text") or ing.get("doc_html")
            if not has_meaningful_text(doc):
                doc = doc or ""
            return {
                "success": True,
                "data": {
                    "health_issue_name": health_issue.get("name"),
                    "health_issue_id": disease_id,
                    "symptom_name": symptom.get("name"),
                    "symptom_id": symptom.get("id"),
                    "product_name": product.get("name"),
                    "product_id": product.get("id"),
                    "ingredient_name": ing.get("ingredient"),
                    "amount": ing.get("amount"),
                    "benefit_doc": doc,
                    "doc_text": doc,
                },
            }

    # Fallback: use the generic ingredient fetcher (it checks baseline docs + symptom chains)
    return _fetch_specific_ingredient_benefit(
        {
            "product_name": product_name or "baseline product",
            "ingredient_name": ingredient_name,
            "symptom_name": symptom.get("name"),
        },
        session,
    )


def _fetch_hi_product_relationship(params: dict, session: dict) -> dict:
    """
    (4.i) HI <-> Product relational overview.
    Same as legacy hi_product_formulation/product_disease_relationship.
    """
    return _fetch_product_disease_relationship(params, session)


def _fetch_hi_product_ingredient_docs(params: dict, session: dict) -> dict:
    """
    (4.ii) HI <-> Product ingredient doc per ingredient.

    Required: product_name + ingredient_name
    We prioritize health_issue.baseline_product_docs.ingredient_chunks.
    Fallback: product formulation only.
    """
    product_name = (params.get("product_name") or "").strip()
    ingredient_name = (params.get("ingredient_name") or "").strip()

    if not product_name:
        product_name = "baseline product"
    if not ingredient_name:
        return {"success": False, "error": "Missing ingredient_name"}

    health_issue = session.get("health_issue") or {}
    all_products = _get_dataset("products")

    # resolve product (baseline or explicit)
    if product_name.lower() in {"baseline product", "the product", "recommended product"}:
        product_ids = health_issue.get("baseline_product_ids", []) or []
        products = _fetch_by_ids("products", product_ids) if product_ids else []
        if len(products) == 1:
            product = products[0]
        elif len(products) > 1:
            return {
                "success": True,
                "data": {
                    "multiple_products": True,
                    "products": [{"name": p.get("name"), "id": p.get("id")} for p in products],
                    "message": "Which baseline product do you mean?",
                },
            }
        else:
            return {"success": False, "error": "No baseline products found"}
    else:
        product = find_item_by_name(product_name, all_products)

    if not product:
        return {"success": False, "error": f"Product '{product_name}' not found"}

    ingredient_query_norm = norm_text(ingredient_name)

    def _ingredient_matches(candidate: str) -> bool:
        c = norm_text(candidate or "")
        if not c or not ingredient_query_norm:
            return False
        return ingredient_query_norm in c or c in ingredient_query_norm

    # Search HI baseline product docs for ingredient chunk
    baseline_docs = (health_issue.get("baseline_product_docs") or [])
    for doc in baseline_docs:
        if doc.get("product_id") != product.get("id"):
            continue
        for chunk in doc.get("ingredient_chunks") or []:
            if _ingredient_matches(chunk.get("ingredient")):
                benefit = chunk.get("doc_text") or chunk.get("doc_html") or ""
                return {
                    "success": True,
                    "data": {
                        "health_issue_name": health_issue.get("name"),
                        "health_issue_id": health_issue.get("id"),
                        "product_name": product.get("name"),
                        "product_id": product.get("id"),
                        "ingredient_name": chunk.get("ingredient"),
                        "amount": chunk.get("amount"),
                        "benefit_doc": benefit,
                        "doc_text": benefit,
                    },
                }

    # Fallback: if formulation matches, return with empty doc
    for ing in product.get("formulation") or []:
        if isinstance(ing, dict) and _ingredient_matches(ing.get("ingredient")):
            return {
                "success": True,
                "data": {
                    "health_issue_name": health_issue.get("name"),
                    "health_issue_id": health_issue.get("id"),
                    "product_name": product.get("name"),
                    "product_id": product.get("id"),
                    "ingredient_name": ing.get("ingredient"),
                    "amount": ing.get("amount"),
                    "benefit_doc": "",
                    "doc_text": "",
                },
            }

    return {"success": False, "error": f"Ingredient '{ingredient_name}' not found for product '{product.get('name')}'"}


def _fetch_hi_remedy_relationship(params: dict, session: dict) -> dict:
    """
    (5.i) HI <-> Remedy relational overview.
    Same as legacy remedy_disease_relationship.
    """
    return _fetch_remedy_disease_relationship(params, session)


def _fetch_hi_remedy_instructions(params: dict, session: dict) -> dict:
    """
    (5.ii) HI <-> Remedy instructions sub-route.
    Same as legacy remedy_details.
    """
    return _fetch_remedy_details(params, session)


# -------------------------------------------------------------------------
# 6) Foods (NEW plan fetchers)
# -------------------------------------------------------------------------

def _fetch_hi_foods_overview(params: dict, session: dict) -> dict:
    """
    (6) Health Issue <-> Foods (main).
    Returns both include + avoid lists, unless include_or_avoid is specified.
    """
    include_or_avoid = (params.get("include_or_avoid") or "").lower().strip() or None
    return _fetch_food_recommendations({"include_or_avoid": include_or_avoid}, session)


def _fetch_hi_food_include_overview(session: dict) -> dict:
    """(6.i) Foods to add/include."""
    return _fetch_food_recommendations({"include_or_avoid": "include"}, session)


def _fetch_hi_food_avoid_overview(session: dict) -> dict:
    """(6.ii) Foods to avoid."""
    return _fetch_food_recommendations({"include_or_avoid": "avoid"}, session)


def _fetch_hi_food_relationship(params: dict, session: dict) -> dict:
    """
    (6.sub) Health Issue <-> Food relationship (WHY).
    Uses health_issue_foods.reason/notes/doc_text/doc_html for explanation.
    """
    food_name = (params.get("food_name") or "").strip()
    include_or_avoid = (params.get("include_or_avoid") or "").lower().strip() or None

    if not food_name:
        return {"success": False, "error": "Missing food_name"}

    health_issue = session.get("health_issue") or {}
    health_issue_id = health_issue.get("id")
    if not health_issue_id:
        return {"success": False, "error": "Missing health issue in session"}

    all_foods = _get_dataset("foods")
    food = _find_food_by_name(food_name, all_foods)
    if not food:
        return {"success": False, "error": f"Food '{food_name}' not found"}

    hi_foods = _get_dataset("health_issue_foods")

    link = None
    for row in hi_foods:
        if row.get("health_issue_id") != health_issue_id:
            continue
        if row.get("food_id") != food.get("id"):
            continue
        link = row
        break

    if not link:
        return {
            "success": True,
            "data": {
                "health_issue_name": health_issue.get("name"),
                "health_issue_id": health_issue_id,
                "food_name": food.get("name"),
                "food_id": food.get("id"),
                "relationship_type": None,
                "priority": None,
                "reason": None,
                "notes": None,
                "relationship_doc": None,
                "food_overview": food.get("overview"),
                "benefits": food.get("benefits", []),
                "risks": food.get("risks", []),
                "preparation_tips": food.get("preparation_tips"),
                "serving_suggestions": food.get("serving_suggestions"),
                "nutritional_context": food.get("nutritional_context"),
                "tags": food.get("tags", []),
                "aliases": food.get("aliases", []),
                "message": (
                    "No condition-specific relationship entry was found for this food, "
                    "so this is general guidance."
                ),
            },
        }

    relationship_type = (link.get("relationship_type") or "").lower().strip() or None

    mismatch = None
    if include_or_avoid in {"include", "avoid"} and relationship_type and include_or_avoid != relationship_type:
        mismatch = f"Requested '{include_or_avoid}' but saved relationship is '{relationship_type}'."

    return {
        "success": True,
        "data": {
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue_id,
            "food_name": food.get("name"),
            "food_id": food.get("id"),
            "relationship_type": relationship_type,
            "priority": link.get("priority"),
            "reason": link.get("reason"),
            "notes": link.get("notes"),
            "relationship_doc": link.get("doc_text") or link.get("doc_html"),
            "food_overview": food.get("overview"),
            "benefits": food.get("benefits", []),
            "risks": food.get("risks", []),
            "preparation_tips": food.get("preparation_tips"),
            "serving_suggestions": food.get("serving_suggestions"),
            "nutritional_context": food.get("nutritional_context"),
            "tags": food.get("tags", []),
            "aliases": food.get("aliases", []),
            "mismatch_note": mismatch,
        },
    }


# =============================================================================
# LEGACY FETCHERS (original code kept, with minimal edits only when required)
# =============================================================================

def _fetch_symptom_disease_relationship(params: dict, session: dict) -> dict:
    """Fetch the doc_hi_sym_text explaining why symptom is linked to condition."""
    symptom_name = params.get("symptom_name", "")
    health_issue = session.get("health_issue") or {}
    disease_id = health_issue.get("id")

    if not symptom_name or not disease_id:
        return {"success": False, "error": "Missing symptom name or health issue"}

    symptoms = _get_dataset("symptoms")
    symptom = find_item_by_name(symptom_name, symptoms)
    if not symptom:
        return {"success": False, "error": f"Symptom '{symptom_name}' not found"}

    disease_symptoms = _get_dataset("disease_symptoms")
    link = None
    for ds in disease_symptoms:
        if ds.get("disease_id") == disease_id and ds.get("symptom_id") == symptom.get("id"):
            link = ds
            break

    user_context = None
    for cs in session.get("confirmed_symptoms", []):
        if cs.get("id") == symptom.get("id"):
            user_context = cs.get("user_context")
            break

    return {
        "success": True,
        "data": {
            "symptom_name": symptom.get("name"),
            "symptom_id": symptom.get("id"),
            "symptom_overview": symptom.get("overview"),
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue.get("id"),
            "relationship_doc": (link.get("doc_hi_sym_text") or link.get("doc_hi_sym_html")) if link else None,
            "is_hallmark": link.get("is_hallmark") if link else False,
            "user_context": user_context,
        },
    }


def _fetch_product_disease_relationship(params: dict, session: dict) -> dict:
    """Fetch baseline_product_docs explaining how product helps condition."""
    product_name = params.get("product_name", "")
    health_issue = session.get("health_issue") or {}

    if not product_name or product_name.lower() in ["baseline product", "the product", "recommended product"]:
        product_ids = health_issue.get("baseline_product_ids", [])
        if product_ids:
            products = _fetch_by_ids("products", product_ids)
            if len(products) == 1:
                product_name = products[0].get("name")
            else:
                return _fetch_all_product_relationships(session)

    all_products = _get_dataset("products")
    product = find_item_by_name(product_name, all_products)
    if not product:
        return {"success": False, "error": f"Product '{product_name}' not found"}

    baseline_docs = health_issue.get("baseline_product_docs", [])
    product_doc = None
    for doc in baseline_docs:
        if doc.get("product_id") == product.get("id"):
            product_doc = doc
            break

    relationship_doc = None
    if product_doc:
        raw_doc = product_doc.get("doc_text") or product_doc.get("doc_html")
        if has_meaningful_text(raw_doc):
            relationship_doc = raw_doc

    ingredient_details = []
    if product_doc:
        for chunk in product_doc.get("ingredient_chunks", []):
            benefit = chunk.get("doc_text") or chunk.get("doc_html")
            if not has_meaningful_text(benefit):
                continue
            ingredient_details.append(
                {
                    "ingredient": chunk.get("ingredient"),
                    "amount": chunk.get("amount"),
                    "benefit": benefit,
                }
            )

    symptom_ingredient_details = []
    disease_id = health_issue.get("id")
    disease_symptoms = _get_dataset("disease_symptoms")
    symptoms = _get_dataset("symptoms")
    symptom_name_map = {s.get("id"): s.get("name") or s.get("id") for s in symptoms}
    for link in disease_symptoms:
        if link.get("disease_id") != disease_id:
            continue
        symptom_id = link.get("symptom_id")
        symptom_name = symptom_name_map.get(symptom_id, symptom_id)
        for product_chunk in link.get("doc_ingredient_chunks") or []:
            if product_chunk.get("product_id") != product.get("id"):
                continue
            for ingredient_chunk in product_chunk.get("ingredients") or []:
                benefit = ingredient_chunk.get("doc_text") or ingredient_chunk.get("doc_html")
                if not has_meaningful_text(benefit):
                    continue
                symptom_ingredient_details.append(
                    {
                        "symptom_id": symptom_id,
                        "symptom_name": symptom_name,
                        "ingredient": ingredient_chunk.get("ingredient"),
                        "amount": ingredient_chunk.get("amount"),
                        "benefit": benefit,
                    }
                )

    return {
        "success": True,
        "data": {
            "product_name": product.get("name"),
            "product_id": product.get("id"),
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue.get("id"),
            "relationship_doc": relationship_doc,
            "ingredient_benefits": ingredient_details,
            "symptom_ingredient_benefits": symptom_ingredient_details,
            "product_overview": product.get("overview") or product.get("description"),
        },
    }


def _fetch_all_product_relationships(session: dict) -> dict:
    """Fetch relationships for all baseline products."""
    health_issue = session.get("health_issue") or {}
    product_ids = health_issue.get("baseline_product_ids", [])
    baseline_docs = health_issue.get("baseline_product_docs", [])

    products = _fetch_by_ids("products", product_ids)

    results = []
    for product in products:
        product_doc = None
        for doc in baseline_docs:
            if doc.get("product_id") == product.get("id"):
                product_doc = doc
                break

        ingredient_details = []
        relationship_doc = None
        if product_doc:
            raw_doc = product_doc.get("doc_text") or product_doc.get("doc_html")
            if has_meaningful_text(raw_doc):
                relationship_doc = raw_doc
            for chunk in product_doc.get("ingredient_chunks", []):
                benefit = chunk.get("doc_text") or chunk.get("doc_html")
                if not has_meaningful_text(benefit):
                    continue
                ingredient_details.append(
                    {
                        "ingredient": chunk.get("ingredient"),
                        "amount": chunk.get("amount"),
                        "benefit": benefit,
                    }
                )

        results.append(
            {
                "product_name": product.get("name"),
                "product_id": product.get("id"),
                "relationship_doc": relationship_doc,
                "ingredient_benefits": ingredient_details,
            }
        )

    return {
        "success": True,
        "data": {
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue.get("id"),
            "products": results,
        },
    }


def _fetch_baseline_products(session: dict) -> dict:
    """Fetch list of baseline products."""
    health_issue = session.get("health_issue") or {}
    product_ids = health_issue.get("baseline_product_ids", [])
    products = _fetch_by_ids("products", product_ids)

    return {
        "success": True,
        "data": {
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue.get("id"),
            "products": [
                {
                    "name": p.get("name"),
                    "id": p.get("id"),
                    "dosage": p.get("recommended_dosage"),
                    "duration": p.get("duration_of_use"),
                }
                for p in products
            ],
        },
    }


def _fetch_baseline_remedies(session: dict) -> dict:
    """Fetch list of baseline remedies."""
    health_issue = session.get("health_issue") or {}
    remedy_ids = health_issue.get("baseline_remedy_ids", [])
    remedies = _fetch_by_ids("remedies", remedy_ids)

    return {
        "success": True,
        "data": {
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue.get("id"),
            "remedies": [
                {
                    "name": r.get("name"),
                    "id": r.get("id"),
                    "instructions": r.get("instructions"),
                    "action_type": r.get("action_type"),
                }
                for r in remedies
            ],
        },
    }


# ----------------------------
# legacy product details/ingredients/specific ingredient/product-symptom/remedy/foods
# (your original implementations are kept below with NO changes except small safety tweaks)
# ----------------------------

def _fetch_product_details(params: dict, session: dict) -> dict:
    """Fetch specific details about a product."""
    product_name = params.get("product_name", "")
    symptom_name = params.get("symptom_name", "") or session.get("last_mentioned_symptom")

    health_issue = session.get("health_issue") or {}
    if not product_name or product_name.lower() in ["baseline product", "the product"]:
        product_ids = health_issue.get("baseline_product_ids", [])
        products = _fetch_by_ids("products", product_ids)
        if len(products) == 1:
            product = products[0]
        elif products:
            return {
                "success": True,
                "data": {
                    "multiple_products": True,
                    "products": [{"name": p.get("name"), "id": p.get("id")} for p in products],
                },
            }
        else:
            return {"success": False, "error": "No baseline products found"}
    else:
        all_products = _get_dataset("products")
        product = find_item_by_name(product_name, all_products)

    if not product:
        return {"success": False, "error": f"Product '{product_name}' not found"}

    warnings = product.get("warnings", [])
    if isinstance(warnings, list):
        warnings = "; ".join(warnings)

    selected_dosage = product.get("recommended_dosage")
    dosage_source = "product_baseline" if selected_dosage else None
    selected_symptom = None

    if symptom_name:
        symptoms = _get_dataset("symptoms")
        symptom = find_item_by_name(symptom_name, symptoms)
        if symptom:
            selected_symptom = symptom.get("name")
            disease_id = health_issue.get("id")
            disease_symptoms = _get_dataset("disease_symptoms")
            hi_dosage = None
            for link in disease_symptoms:
                if link.get("disease_id") != disease_id or link.get("symptom_id") != symptom.get("id"):
                    continue
                for chunk in link.get("doc_ingredient_chunks") or []:
                    if chunk.get("product_id") == product.get("id") and chunk.get("dosage"):
                        hi_dosage = chunk.get("dosage")
                        break
                if hi_dosage:
                    break
            if hi_dosage:
                selected_dosage = hi_dosage
                dosage_source = "hi_symptom_rec_products"
            else:
                direct_dosage = None
                for link in symptom.get("linked_products") or []:
                    if link.get("product_id") != product.get("id"):
                        continue
                    direct_dosage = link.get("dosage") or link.get("recommended_dosage") or link.get("dose")
                    if direct_dosage:
                        break
                if direct_dosage:
                    selected_dosage = direct_dosage
                    dosage_source = "symptom_product_direct"

    return {
        "success": True,
        "data": {
            "name": product.get("name"),
            "id": product.get("id"),
            "dosage": selected_dosage,
            "dosage_source": dosage_source,
            "symptom_name": selected_symptom,
            "duration": product.get("duration_of_use"),
            "directions": product.get("directions"),
            "warnings": warnings,
            "ingredients": product.get("formulation"),
            "overview": product.get("overview") or product.get("description"),
        },
    }


def _fetch_product_ingredients_list(params: dict, session: dict) -> dict:
    """Fetch list of ingredients and benefits for baseline or symptom-targeted product."""
    product_name = params.get("product_name", "")
    health_issue = session.get("health_issue") or {}

    if not product_name or product_name.lower() in ["baseline product", "the product", "recommended product"]:
        product_ids = health_issue.get("baseline_product_ids", [])
        if product_ids:
            products = _fetch_by_ids("products", product_ids)
            if len(products) == 1:
                product_name = products[0].get("name")
            elif products:
                return {
                    "success": True,
                    "data": {
                        "multiple_products": True,
                        "products": [{"name": p.get("name"), "id": p.get("id")} for p in products],
                        "message": "Which product would you like to know about?",
                    },
                }
        if not product_name:
            return {"success": False, "error": "No baseline products found"}

    all_products = _get_dataset("products")
    product = find_item_by_name(product_name, all_products)
    if not product:
        return {"success": False, "error": f"Product '{product_name}' not found"}

    baseline_docs = health_issue.get("baseline_product_docs", [])
    product_doc = None
    for doc in baseline_docs:
        if doc.get("product_id") == product.get("id"):
            product_doc = doc
            break

    ingredients = []
    source = "hi_product_formulation"

    if product_doc:
        for chunk in product_doc.get("ingredient_chunks", []):
            ingredient_name = chunk.get("ingredient", "")
            amount = chunk.get("amount", "")
            benefit = chunk.get("doc_text") or chunk.get("doc_html") or ""
            brief_benefit = summarize_text(benefit, max_chars=180, max_sentences=1)
            ingredients.append(
                {
                    "ingredient": ingredient_name,
                    "amount": amount,
                    "brief_benefit": brief_benefit,
                    "symptom_name": None,
                    "has_detailed_doc": bool(benefit),
                }
            )
    else:
        source = "hi_symptom_rec_products"
        disease_id = health_issue.get("id")
        disease_symptoms = _get_dataset("disease_symptoms")
        symptoms = _get_dataset("symptoms")
        symptom_name_map = {s.get("id"): s.get("name") or s.get("id") for s in symptoms}
        for link in disease_symptoms:
            if link.get("disease_id") != disease_id:
                continue
            symptom_name_for_link = symptom_name_map.get(link.get("symptom_id"))
            for product_chunk in link.get("doc_ingredient_chunks") or []:
                if product_chunk.get("product_id") != product.get("id"):
                    continue
                for ing in product_chunk.get("ingredients") or []:
                    benefit = ing.get("doc_text") or ing.get("doc_html") or ""
                    ingredients.append(
                        {
                            "ingredient": ing.get("ingredient"),
                            "amount": ing.get("amount"),
                            "brief_benefit": summarize_text(benefit, max_chars=180, max_sentences=1),
                            "symptom_name": symptom_name_for_link,
                            "has_detailed_doc": bool(benefit),
                        }
                    )

    if not ingredients:
        source = "product_formulation_only"
        for ing in product.get("formulation") or []:
            if isinstance(ing, dict):
                ingredients.append(
                    {
                        "ingredient": ing.get("ingredient"),
                        "amount": ing.get("amount"),
                        "brief_benefit": "",
                        "symptom_name": None,
                        "has_detailed_doc": False,
                    }
                )
            else:
                ingredients.append(
                    {
                        "ingredient": str(ing),
                        "amount": "",
                        "brief_benefit": "",
                        "symptom_name": None,
                        "has_detailed_doc": False,
                    }
                )

    if not ingredients:
        return {"success": False, "error": f"No ingredient documentation found for '{product_name}'"}

    return {
        "success": True,
        "data": {
            "product_name": product.get("name"),
            "product_id": product.get("id"),
            "health_issue_name": health_issue.get("name"),
            "ingredients": ingredients,
            "total_ingredients": len(ingredients),
            "source": source,
        },
    }


def _fetch_specific_ingredient_benefit(params: dict, session: dict) -> dict:
    """Fetch ingredient docs from HI-level product docs + symptom-level continuation docs."""
    product_name = params.get("product_name", "")
    ingredient_name = params.get("ingredient_name", "")
    symptom_name = params.get("symptom_name", "")
    health_issue = session.get("health_issue") or {}
    disease_id = health_issue.get("id")

    if not ingredient_name:
        return {"success": False, "error": "Please specify which ingredient you want to know about"}

    ingredient_query_norm = norm_text(ingredient_name)

    def _ingredient_matches(candidate: str) -> bool:
        candidate_norm = norm_text(candidate or "")
        if not candidate_norm or not ingredient_query_norm:
            return False
        return ingredient_query_norm in candidate_norm or candidate_norm in ingredient_query_norm

    all_products = _get_dataset("products")
    target_products: list[dict] = []
    if not product_name or product_name.lower() in ["baseline product", "the product", "recommended product"]:
        product_ids = health_issue.get("baseline_product_ids", [])
        target_products = _fetch_by_ids("products", product_ids) if product_ids else []
    else:
        product = find_item_by_name(product_name, all_products)
        if not product:
            return {"success": False, "error": f"Product '{product_name}' not found"}
        target_products = [product]

    if not target_products:
        return {"success": False, "error": "No baseline products found for this condition"}

    target_product_ids = {prod.get("id") for prod in target_products if prod.get("id")}
    target_product_map = {prod.get("id"): prod for prod in target_products if prod.get("id")}

    symptoms = _get_dataset("symptoms")
    symptom_filter = find_symptom_by_name(symptom_name, symptoms) if symptom_name else None
    symptom_name_map = {s.get("id"): s.get("name") or s.get("id") for s in symptoms}

    baseline_docs = health_issue.get("baseline_product_docs", [])
    baseline_match = None
    for doc in baseline_docs:
        product_id = doc.get("product_id")
        if product_id not in target_product_ids:
            continue
        for chunk in doc.get("ingredient_chunks", []):
            if _ingredient_matches(chunk.get("ingredient")):
                baseline_match = {
                    "product_id": product_id,
                    "product_name": target_product_map.get(product_id, {}).get("name") or product_id,
                    "ingredient_name": chunk.get("ingredient"),
                    "amount": chunk.get("amount"),
                    "benefit_doc": chunk.get("doc_text") or chunk.get("doc_html"),
                }
                break
        if baseline_match:
            break

    symptom_matches = []
    disease_symptoms = _get_dataset("disease_symptoms")
    for link in disease_symptoms:
        if link.get("disease_id") != disease_id:
            continue
        if symptom_filter and link.get("symptom_id") != symptom_filter.get("id"):
            continue
        symptom_id = link.get("symptom_id")
        symptom_label = symptom_name_map.get(symptom_id, symptom_id)
        symptom_condition_doc = link.get("doc_hi_sym_text") or link.get("doc_hi_sym_html")
        for product_chunk in link.get("doc_ingredient_chunks") or []:
            product_id = product_chunk.get("product_id")
            if product_id not in target_product_ids:
                continue
            for ingredient_chunk in product_chunk.get("ingredients") or []:
                if not _ingredient_matches(ingredient_chunk.get("ingredient")):
                    continue
                symptom_matches.append(
                    {
                        "symptom_id": symptom_id,
                        "symptom_name": symptom_label,
                        "symptom_condition_doc": symptom_condition_doc,
                        "product_id": product_id,
                        "product_name": target_product_map.get(product_id, {}).get("name") or product_id,
                        "ingredient_name": ingredient_chunk.get("ingredient"),
                        "amount": ingredient_chunk.get("amount"),
                        "benefit_doc": ingredient_chunk.get("doc_text") or ingredient_chunk.get("doc_html"),
                    }
                )

    if not baseline_match and not symptom_matches:
        available = set()
        for doc in baseline_docs:
            if doc.get("product_id") in target_product_ids:
                for chunk in doc.get("ingredient_chunks", []):
                    if chunk.get("ingredient"):
                        available.add(chunk.get("ingredient"))
        for link in disease_symptoms:
            if link.get("disease_id") != disease_id:
                continue
            for product_chunk in link.get("doc_ingredient_chunks") or []:
                if product_chunk.get("product_id") not in target_product_ids:
                    continue
                for ingredient_chunk in product_chunk.get("ingredients") or []:
                    if ingredient_chunk.get("ingredient"):
                        available.add(ingredient_chunk.get("ingredient"))
        available_list = sorted(available)
        extra = f" Available ingredients: {', '.join(available_list)}" if available_list else ""
        return {"success": False, "error": f"Ingredient '{ingredient_name}' not found.{extra}"}

    primary = baseline_match or symptom_matches[0]
    return {
        "success": True,
        "data": {
            "product_name": primary.get("product_name"),
            "product_id": primary.get("product_id"),
            "ingredient_name": primary.get("ingredient_name"),
            "amount": primary.get("amount"),
            "benefit_doc": primary.get("benefit_doc"),
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue.get("id"),
            "symptom_name": symptom_filter.get("name") if symptom_filter else (symptom_matches[0].get("symptom_name") if symptom_matches else None),
            "symptom_id": symptom_filter.get("id") if symptom_filter else (symptom_matches[0].get("symptom_id") if symptom_matches else None),
            "symptom_chain_docs": symptom_matches,
            "has_hi_product_doc": bool(baseline_match and has_meaningful_text(baseline_match.get("benefit_doc"))),
        },
    }


def _fetch_product_symptom_relationship(params: dict, session: dict) -> dict:
    """Fetch product->symptom data with strict dosage-source priority."""
    symptom_name = (params.get("symptom_name") or "").strip()
    product_name = (params.get("product_name") or "").strip()

    health_issue = session.get("health_issue") or {}
    disease_id = health_issue.get("id")
    if not disease_id:
        return {"success": False, "error": "Missing health issue in session"}

    symptoms = _get_dataset("symptoms")
    symptom_name_map = {s.get("id"): s.get("name") or s.get("id") for s in symptoms if s.get("id")}

    symptom = None
    if symptom_name:
        symptom = find_item_by_name(symptom_name, symptoms) or find_symptom_by_name(symptom_name, symptoms)
    if not symptom and session.get("last_mentioned_symptom"):
        symptom = find_item_by_name(session.get("last_mentioned_symptom"), symptoms)
    if not symptom:
        return {"success": False, "error": "Missing or unknown symptom_name"}

    all_products = _get_dataset("products")
    products_by_id = {p.get("id"): p for p in all_products if p.get("id")}
    disease_symptoms = _get_dataset("disease_symptoms")

    link = next(
        (
            row
            for row in disease_symptoms
            if row.get("disease_id") == disease_id and row.get("symptom_id") == symptom.get("id")
        ),
        None,
    )

    candidate_product_ids: list[str] = []
    if link:
        for chunk in link.get("doc_ingredient_chunks") or []:
            pid = chunk.get("product_id")
            if pid and pid not in candidate_product_ids:
                candidate_product_ids.append(pid)

    # Fallback from session symptom links
    for cs in session.get("confirmed_symptoms") or []:
        if cs.get("id") != symptom.get("id"):
            continue
        for lp in cs.get("linked_products") or []:
            pid = lp.get("product_id")
            if pid and pid not in candidate_product_ids:
                candidate_product_ids.append(pid)

    if not candidate_product_ids:
        return {
            "success": False,
            "error": f"No linked products found for symptom '{symptom.get('name')}'.",
        }

    candidates = [products_by_id[pid] for pid in candidate_product_ids if pid in products_by_id]
    if not candidates:
        return {
            "success": False,
            "error": f"No product records found for symptom '{symptom.get('name')}'.",
        }

    selected_product = None
    if product_name and product_name.lower() not in {"the product", "this product", "baseline product", "recommended product"}:
        selected_product = find_item_by_name(product_name, candidates) or find_item_by_name(product_name, all_products)
        if not selected_product:
            return {"success": False, "error": f"Product '{product_name}' not found"}

    if not selected_product and len(candidates) > 1:
        options = []
        for product in candidates:
            pid = product.get("id")
            dosage = None
            if link:
                for chunk in link.get("doc_ingredient_chunks") or []:
                    if chunk.get("product_id") == pid and chunk.get("dosage"):
                        dosage = chunk.get("dosage")
                        break
            options.append({"name": product.get("name"), "id": pid, "dosage": dosage})
        return {
            "success": True,
            "data": {
                "multiple_products": True,
                "products": options,
                "symptom_name": symptom.get("name"),
                "symptom_id": symptom.get("id"),
            },
        }

    if not selected_product:
        selected_product = candidates[0]

    selected_pid = selected_product.get("id")

    dosage = selected_product.get("recommended_dosage")
    ingredient_benefits_for_symptom: list[dict] = []
    symptom_specific_doc = None

    if link:
        symptom_specific_doc = link.get("doc_hi_sym_text") or link.get("doc_hi_sym_html")
        for chunk in link.get("doc_ingredient_chunks") or []:
            if chunk.get("product_id") != selected_pid:
                continue
            if chunk.get("dosage"):
                dosage = chunk.get("dosage")
            for ing in chunk.get("ingredients") or []:
                ingredient_benefits_for_symptom.append(
                    {
                        "ingredient": ing.get("ingredient"),
                        "benefit_for_symptom": ing.get("doc_text") or ing.get("doc_html"),
                        "amount": ing.get("amount"),
                    }
                )
            break

    general_relationship = None
    for doc in health_issue.get("baseline_product_docs") or []:
        if doc.get("product_id") != selected_pid:
            continue
        general_relationship = doc.get("doc_text") or doc.get("doc_html")
        if not dosage:
            dosage = doc.get("dosage")
        break

    return {
        "success": True,
        "data": {
            "product_name": selected_product.get("name"),
            "product_id": selected_pid,
            "symptom_name": symptom.get("name"),
            "symptom_id": symptom.get("id"),
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": disease_id,
            "symptom_specific_doc": symptom_specific_doc,
            "relationship_doc": symptom_specific_doc,
            "general_relationship": general_relationship,
            "dosage": dosage,
            "ingredient_benefits_for_symptom": ingredient_benefits_for_symptom,
        },
    }


def _fetch_remedy_disease_relationship(params: dict, session: dict) -> dict:
    """Fetch why a specific remedy is recommended for the health condition."""
    remedy_name = (params.get("remedy_name") or "").strip()
    health_issue = session.get("health_issue") or {}

    remedy_ids = health_issue.get("baseline_remedy_ids") or []
    baseline_remedies = _fetch_by_ids("remedies", remedy_ids) if remedy_ids else []
    all_remedies = _get_dataset("remedies")

    selected_remedy = None
    if remedy_name and remedy_name.lower() not in {"the remedy", "this remedy", "baseline remedy", "recommended remedy"}:
        selected_remedy = find_item_by_name(remedy_name, baseline_remedies) or find_item_by_name(remedy_name, all_remedies)
        if not selected_remedy:
            return {"success": False, "error": f"Remedy '{remedy_name}' not found"}
    else:
        if len(baseline_remedies) > 1:
            return {
                "success": True,
                "data": {
                    "multiple_remedies": True,
                    "remedies": [{"name": r.get("name"), "id": r.get("id")} for r in baseline_remedies],
                },
            }
        if baseline_remedies:
            selected_remedy = baseline_remedies[0]
        elif all_remedies:
            selected_remedy = all_remedies[0]

    if not selected_remedy:
        return {"success": False, "error": "No remedy found"}

    remedy_doc = None
    for doc in health_issue.get("baseline_remedy_docs") or []:
        if doc.get("remedy_id") == selected_remedy.get("id"):
            remedy_doc = doc.get("doc_text") or doc.get("doc_html")
            break

    return {
        "success": True,
        "data": {
            "remedy_name": selected_remedy.get("name"),
            "remedy_id": selected_remedy.get("id"),
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue.get("id"),
            "relationship_doc": remedy_doc or selected_remedy.get("overview") or selected_remedy.get("content_text"),
            "instructions": selected_remedy.get("instructions"),
            "duration": selected_remedy.get("duration"),
            "dosage": selected_remedy.get("dosage_amount"),
        },
    }


def _fetch_remedy_symptom_relationship(params: dict, session: dict) -> dict:
    """Fetch how a specific remedy helps with a specific symptom."""
    remedy_name = (params.get("remedy_name") or "").strip()
    symptom_name = (params.get("symptom_name") or "").strip()
    health_issue = session.get("health_issue") or {}

    all_remedies = _get_dataset("remedies")
    remedy = find_item_by_name(remedy_name, all_remedies) if remedy_name else None
    if not remedy:
        baseline_ids = health_issue.get("baseline_remedy_ids") or []
        baseline_remedies = _fetch_by_ids("remedies", baseline_ids) if baseline_ids else []
        if len(baseline_remedies) == 1:
            remedy = baseline_remedies[0]
    if not remedy:
        return {"success": False, "error": "Remedy not found"}

    matched_symptom = None
    for cs in session.get("confirmed_symptoms") or []:
        if symptom_name and norm_text(symptom_name) not in norm_text(cs.get("name") or ""):
            continue
        matched_symptom = cs
        break

    relationship_doc = None
    if matched_symptom:
        for link in matched_symptom.get("linked_remedies") or []:
            if link.get("remedy_id") == remedy.get("id"):
                relationship_doc = link.get("doc_text") or link.get("doc_html")
                break

    return {
        "success": True,
        "data": {
            "remedy_name": remedy.get("name"),
            "remedy_id": remedy.get("id"),
            "symptom_name": matched_symptom.get("name") if matched_symptom else symptom_name,
            "symptom_id": matched_symptom.get("id") if matched_symptom else None,
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue.get("id"),
            "relationship_doc": relationship_doc or remedy.get("overview") or remedy.get("content_text"),
            "instructions": remedy.get("instructions"),
            "duration": remedy.get("duration"),
            "dosage": remedy.get("dosage_amount"),
        },
    }


def _fetch_remedy_details(params: dict, session: dict) -> dict:
    """Fetch specific details about a remedy."""
    remedy_name = (params.get("remedy_name") or "").strip()
    health_issue = session.get("health_issue") or {}
    remedy_ids = health_issue.get("baseline_remedy_ids") or []
    baseline_remedies = _fetch_by_ids("remedies", remedy_ids) if remedy_ids else []
    all_remedies = _get_dataset("remedies")

    if not remedy_name or remedy_name.lower() in {"the remedy", "this remedy", "baseline remedy", "recommended remedy"}:
        if len(baseline_remedies) > 1:
            return {
                "success": True,
                "data": {
                    "multiple_remedies": True,
                    "remedies": [{"name": r.get("name"), "id": r.get("id")} for r in baseline_remedies],
                },
            }
        if baseline_remedies:
            remedy = baseline_remedies[0]
        else:
            return {"success": False, "error": "No baseline remedy found"}
    else:
        remedy = find_item_by_name(remedy_name, baseline_remedies) or find_item_by_name(remedy_name, all_remedies)
        if not remedy:
            return {"success": False, "error": f"Remedy '{remedy_name}' not found"}

    warnings = remedy.get("warnings")
    if isinstance(warnings, list):
        warnings = "; ".join([str(w).strip() for w in warnings if str(w).strip()])

    return {
        "success": True,
        "data": {
            "remedy_name": remedy.get("name"),
            "remedy_id": remedy.get("id"),
            "instructions": remedy.get("instructions"),
            "dosage": remedy.get("dosage_amount"),
            "duration": remedy.get("duration"),
            "warnings": warnings,
        },
    }


def _fetch_symptom_overview(params: dict, session: dict) -> dict:
    """Fetch basic + detailed info about a symptom."""
    symptom_name = (params.get("symptom_name") or "").strip()
    if not symptom_name:
        return {"success": False, "error": "Missing symptom_name"}

    symptoms = _get_dataset("symptoms")
    symptom = find_item_by_name(symptom_name, symptoms) or find_symptom_by_name(symptom_name, symptoms)
    if not symptom:
        return {"success": False, "error": f"Symptom '{symptom_name}' not found"}

    user_context = None
    for cs in session.get("confirmed_symptoms") or []:
        if cs.get("id") == symptom.get("id") or norm_text(cs.get("name") or "") == norm_text(symptom.get("name") or ""):
            user_context = cs.get("user_context")
            break

    health_issue = session.get("health_issue") or {}
    return {
        "success": True,
        "data": {
            "name": symptom.get("name"),
            "id": symptom.get("id"),
            "overview": symptom.get("overview"),
            "detailed_content": symptom.get("content_text") or symptom.get("content_html"),
            "content": symptom.get("content_text") or symptom.get("content_html"),
            "user_context": user_context,
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue.get("id"),
        },
    }


def _fetch_confirmed_symptoms(session: dict) -> dict:
    """Fetch list of confirmed symptoms."""
    confirmed = session.get("confirmed_symptoms") or []
    symptoms_out = []
    for s in confirmed:
        if not isinstance(s, dict):
            continue
        symptoms_out.append(
            {
                "id": s.get("id"),
                "name": s.get("name"),
                "user_context": s.get("user_context"),
            }
        )
    return {"success": True, "data": {"symptoms": symptoms_out}}


def _fetch_red_flags(session: dict) -> dict:
    """Fetch red flags for the condition."""
    health_issue = session.get("health_issue") or {}
    red_flag_ids = health_issue.get("red_flag_ids") or []

    red_flags = []
    if red_flag_ids:
        red_flags = _fetch_by_ids("red_flags", red_flag_ids)
    elif isinstance(health_issue.get("red_flags"), list):
        red_flags = [rf for rf in health_issue.get("red_flags") if isinstance(rf, dict)]

    normalized = []
    for rf in red_flags:
        message = rf.get("message") or rf.get("description") or rf.get("doc_text") or rf.get("doc_html")
        normalized.append(
            {
                "id": rf.get("id"),
                "name": rf.get("name") or "Warning sign",
                "message": summarize_text(message, 260) if message else None,
            }
        )

    return {
        "success": True,
        "data": {
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue.get("id"),
            "red_flags": normalized,
        },
    }


def _fetch_food_recommendations(params: dict, session: dict) -> dict:
    """Fetch food recommendations from HI<->Food links."""
    health_issue = session.get("health_issue") or {}
    health_issue_id = health_issue.get("id")
    include_or_avoid = (params.get("include_or_avoid") or "").lower().strip()

    hi_foods = _get_dataset("health_issue_foods")
    all_foods = _get_dataset("foods")
    foods_map = {f.get("id"): f for f in all_foods}

    include_foods = []
    avoid_foods = []

    for link in hi_foods:
        if link.get("health_issue_id") != health_issue_id:
            continue
        food = foods_map.get(link.get("food_id"))
        if not food:
            continue

        relationship_type = (link.get("relationship_type") or link.get("recommendation") or "").lower().strip()
        if relationship_type not in {"include", "avoid"}:
            relationship_type = "include" if not food.get("risks") else "avoid"

        food_data = {
            "name": food.get("name"),
            "id": food.get("id"),
            "benefits": food.get("benefits", []),
            "risks": food.get("risks", []),
            "relationship_type": relationship_type,
            "reason": link.get("reason"),
            "notes": link.get("notes"),
            "relationship_doc": link.get("doc_text") or link.get("doc_html"),
            "priority": link.get("priority") or 0,
        }

        if relationship_type == "include":
            include_foods.append(food_data)
        else:
            avoid_foods.append(food_data)

    include_foods.sort(key=lambda row: row.get("priority", 0), reverse=True)
    avoid_foods.sort(key=lambda row: row.get("priority", 0), reverse=True)

    if include_or_avoid == "include":
        avoid_foods = []
    elif include_or_avoid == "avoid":
        include_foods = []

    return {
        "success": True,
        "data": {
            "health_issue_name": health_issue.get("name"),
            "health_issue_id": health_issue_id,
            "include": include_foods,
            "avoid": avoid_foods,
        },
    }
