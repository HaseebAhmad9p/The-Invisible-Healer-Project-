"""
Recommendation builder for symptom flow (case_1_track = "symptom").

Builds recommendations for a single confirmed symptom, including symptom‑specific foods.
"""

import logging
from typing import Any

from ..llm_router import _fetch_by_ids, _get_dataset
from .base import (
    to_text,
    doc_text,
    merge_ingredient_docs,
    chunk_ingredient_docs,
    pick_higher_dosage,
    question_product_decisions_by_symptom,
)
from .data_fetchers import get_symptom_foods, get_red_flags_by_ids

logger = logging.getLogger(__name__)


def _build_symptom_products_and_remedies(session: dict, symptom: dict) -> tuple[list[dict], list[dict]]:
    symptom_id = symptom.get("id")
    if not symptom_id:
        return [], []

    health_issue = session.get("health_issue")
    disease_id = health_issue.get("id") if health_issue else None

    products_by_id = {p.get("id"): p for p in _get_dataset("products") if p.get("id")}
    remedies_by_id = {r.get("id"): r for r in _get_dataset("remedies") if r.get("id")}

    # Get HI‑symptom link if disease exists
    disease_symptom_map = {}
    if disease_id:
        ds_links = _get_dataset("disease_symptoms") or []
        disease_symptom_map = {
            link.get("symptom_id"): link
            for link in ds_links
            if link.get("disease_id") == disease_id and link.get("symptom_id")
        }
    ds_link = disease_symptom_map.get(symptom_id) or {}

    # Question decisions for this symptom
    qdecisions_by_symptom = question_product_decisions_by_symptom(session)
    symptom_qdecisions = qdecisions_by_symptom.get(symptom_id, [])

    product_map: dict[str, dict] = {}

    # Direct symptom-product links
    for link in symptom.get("linked_products") or []:
        product_id = link.get("product_id")
        if not product_id:
            continue
        product = products_by_id.get(product_id) or {}
        entry = product_map.setdefault(
            product_id,
            {
                "product_id": product_id,
                "product_name": to_text(product.get("name")) or product_id,
                "dosage": to_text(product.get("recommended_dosage") or product.get("dosage_amount")),
                "direct_symptom_product_doc": "",
                "hi_symptom_product_doc": "",
                "question_product_doc": "",
                "dosage_source": "product",
                "ingredient_docs": [],
            },
        )
        direct_doc = doc_text(link)
        if direct_doc and not entry["direct_symptom_product_doc"]:
            entry["direct_symptom_product_doc"] = direct_doc
        link_dosage = to_text(link.get("dosage"))
        if link_dosage:
            entry["dosage"] = pick_higher_dosage(entry["dosage"], link_dosage)
            if entry["dosage"] == link_dosage:
                entry["dosage_source"] = "symptom_product"
        merge_ingredient_docs(entry["ingredient_docs"], link.get("ingredient_docs") or [], "symptom_product")

    # HI‑symptom product chunks
    for chunk in ds_link.get("doc_ingredient_chunks") or []:
        product_id = chunk.get("product_id")
        if not product_id:
            continue
        product = products_by_id.get(product_id) or {}
        entry = product_map.setdefault(
            product_id,
            {
                "product_id": product_id,
                "product_name": to_text(product.get("name")) or product_id,
                "dosage": to_text(product.get("recommended_dosage") or product.get("dosage_amount")),
                "direct_symptom_product_doc": "",
                "hi_symptom_product_doc": "",
                "question_product_doc": "",
                "dosage_source": "product",
                "ingredient_docs": [],
            },
        )
        hi_dosage = to_text(chunk.get("dosage"))
        if hi_dosage:
            if entry.get("dosage_source") == "hi_symptom_product":
                entry["dosage"] = pick_higher_dosage(entry["dosage"], hi_dosage)
            else:
                entry["dosage"] = hi_dosage
                entry["dosage_source"] = "hi_symptom_product"
        hi_doc = doc_text(chunk)
        if hi_doc and not entry["hi_symptom_product_doc"]:
            entry["hi_symptom_product_doc"] = hi_doc
        merge_ingredient_docs(
            entry["ingredient_docs"],
            chunk_ingredient_docs(chunk, "hi_symptom_product"),
            "hi_symptom_product",
        )

    # Question decisions
    for decision in symptom_qdecisions:
        product_id = decision.get("product_id")
        if not product_id:
            continue
        product = products_by_id.get(product_id) or {}
        entry = product_map.setdefault(
            product_id,
            {
                "product_id": product_id,
                "product_name": to_text(product.get("name")) or product_id,
                "dosage": to_text(product.get("recommended_dosage") or product.get("dosage_amount")),
                "direct_symptom_product_doc": "",
                "hi_symptom_product_doc": "",
                "question_product_doc": "",
                "dosage_source": "product",
                "ingredient_docs": [],
            },
        )
        q_dosage = to_text(decision.get("dosage"))
        if q_dosage:
            entry["dosage"] = pick_higher_dosage(entry.get("dosage"), q_dosage)
            if entry["dosage"] == q_dosage:
                entry["dosage_source"] = "question_decision"
        q_reason = to_text(decision.get("reason") or decision.get("question_text"))
        if q_reason:
            existing = to_text(entry.get("question_product_doc"))
            if not existing:
                entry["question_product_doc"] = q_reason
            elif q_reason.lower() not in existing.lower():
                entry["question_product_doc"] = f"{existing} {q_reason}".strip()

    products = list(product_map.values())

    # Remedies
    remedy_map: dict[str, dict] = {}

    # Direct symptom-remedy links
    for link in symptom.get("linked_remedies") or []:
        remedy_id = link.get("remedy_id")
        if not remedy_id:
            continue
        remedy = remedies_by_id.get(remedy_id) or {}
        entry = remedy_map.setdefault(
            remedy_id,
            {
                "remedy_id": remedy_id,
                "remedy_name": to_text(remedy.get("name")) or remedy_id,
                "instructions": to_text(remedy.get("instructions")),
                "duration": to_text(remedy.get("duration")),
                "doc": "",
                "doc_source": "",
            },
        )
        direct_doc = doc_text(link)
        if direct_doc and not entry["doc"]:
            entry["doc"] = direct_doc
            entry["doc_source"] = "symptom_remedy"

    # HI symptom remedy chunks
    for chunk in ds_link.get("doc_remedy_chunks") or []:
        remedy_id = chunk.get("remedy_id")
        if not remedy_id:
            continue
        remedy = remedies_by_id.get(remedy_id) or {}
        entry = remedy_map.setdefault(
            remedy_id,
            {
                "remedy_id": remedy_id,
                "remedy_name": to_text(remedy.get("name")) or remedy_id,
                "instructions": to_text(remedy.get("instructions")),
                "duration": to_text(remedy.get("duration")),
                "doc": "",
                "doc_source": "",
            },
        )
        hi_doc = doc_text(chunk)
        if hi_doc:
            entry["doc"] = hi_doc
            entry["doc_source"] = "hi_symptom_remedy"

    remedies = list(remedy_map.values())
    return products, remedies


def _build_symptom_foods(symptom_id: str) -> dict[str, list[dict]]:
    """Get foods to include (helps) and avoid (worsens) for a symptom."""
    if not symptom_id:
        return {"foods_to_include": [], "foods_to_avoid": []}

    include, avoid = get_symptom_foods([symptom_id])

    def _normalize(foods: list[dict]) -> list[dict]:
        result = []
        for f in foods:
            link_data = f.get("_link_data", {})
            result.append(
                {
                    "id": f.get("id"),
                    "name": to_text(f.get("name")),
                    "image_url": f.get("image_url"),
                    "priority": link_data.get("priority", 5),
                    "short_reason": to_text(link_data.get("reason")) or to_text(f.get("overview")),
                    "notes": to_text(link_data.get("notes")),
                    "library_path": f"/foods/{f.get('id')}" if f.get("id") else None,
                    "relationship_doc": to_text(link_data.get("doc_text")),
                }
            )
        return result

    return {
        "foods_to_include": _normalize(include),
        "foods_to_avoid": _normalize(avoid),
    }


def _build_safety_footer(session: dict, symptom: dict) -> dict:
    red_flag_ids = symptom.get("red_flag_ids") or []
    red_flags = get_red_flags_by_ids(red_flag_ids)

    warnings = []
    for rf in red_flags:
        message = to_text(rf.get("message"))
        if not message:
            continue
        warnings.append(
            {
                "urgency": to_text(rf.get("urgency")),
                "message": message,
            }
        )

    return {
        "has_red_flags": bool(warnings),
        "red_flags": warnings,
        "default_safety_message": "If your symptoms become severe or worsen, seek medical care.",
    }


def build_symptom_recommendations(session: dict) -> dict:
    confirmed = session.get("confirmed_symptoms") or []
    if not confirmed:
        logger.warning("No confirmed symptom in session; returning empty panel")
        return {
            "layer_1_context": {},
            "layer_2_logic": {},
            "layer_3_recommendations": {
                "symptom_targeted": [],
                "foods": {"foods_to_include": [], "foods_to_avoid": []},
            },
            "layer_4_safety": {},
        }

    symptom = confirmed[0]  # symptom flow should have only one symptom
    symptom_id = symptom.get("id")
    symptom_name = to_text(symptom.get("name")) or "Unknown Symptom"

    products, remedies = _build_symptom_products_and_remedies(session, symptom)
    foods = _build_symptom_foods(symptom_id)
    safety = _build_safety_footer(session, symptom)

    logic = {
        "confirmed_symptom_names": [symptom_name],
        "symptom_count": 1,
    }
    context = {
        "condition_id": symptom_id,
        "condition_name": symptom_name,
        "brief_summary": to_text(symptom.get("overview")),
        "detailed_summary": to_text(symptom.get("content_text") or symptom.get("content_html")),
    }

    return {
        "layer_1_context": context,
        "layer_2_logic": logic,
        "layer_3_recommendations": {
            "symptom_targeted": [
                {
                    "symptom_id": symptom_id,
                    "symptom_name": symptom_name,
                    "symptom_overview": to_text(symptom.get("overview")),
                    "symptom_detailed_overview": to_text(
                        symptom.get("content_text") or symptom.get("content_html")
                    ),
                    "user_context": to_text(symptom.get("user_context")),
                    "recommended_products": products,
                    "recommended_remedies": remedies,
                }
            ],
            "foods": foods,
        },
        "layer_4_safety": safety,
    }