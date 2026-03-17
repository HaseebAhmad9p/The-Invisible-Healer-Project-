"""
Recommendation builder for health‑issue flow (case_1_track = "health_issue").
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

logger = logging.getLogger(__name__)


def _build_context_anchor(session: dict) -> dict:
    health_issue = session.get("health_issue") or {}
    return {
        "condition_id": health_issue.get("id"),
        "condition_name": health_issue.get("name", "your condition"),
        "brief_summary": to_text(health_issue.get("overview")),
        "detailed_summary": to_text(health_issue.get("content_text") or health_issue.get("content_html")),
    }


def _build_logic_bridge(session: dict) -> dict:
    confirmed_symptoms = session.get("confirmed_symptoms") or []
    symptom_names = [to_text(s.get("name")) for s in confirmed_symptoms if to_text(s.get("name"))]
    return {
        "confirmed_symptom_names": symptom_names,
        "symptom_count": len(symptom_names),
    }


def _build_baseline_products(session: dict) -> list[dict]:
    health_issue = session.get("health_issue") or {}
    product_ids = health_issue.get("baseline_product_ids") or []
    baseline_docs = health_issue.get("baseline_product_docs") or []
    baseline_doc_by_id = {doc.get("product_id"): doc for doc in baseline_docs if doc.get("product_id")}

    products_by_id = {p.get("id"): p for p in _fetch_by_ids("products", product_ids)}

    items: list[dict] = []
    for product_id in product_ids:
        product = products_by_id.get(product_id) or {}
        relationship_doc = baseline_doc_by_id.get(product_id) or {}

        dosage = to_text(
            relationship_doc.get("dosage")
            or product.get("recommended_dosage")
            or product.get("dosage_amount")
        )

        ingredient_docs: list[dict] = []
        for chunk in relationship_doc.get("ingredient_chunks") or []:
            ingredient_docs.append(
                {
                    "ingredient": to_text(chunk.get("ingredient")),
                    "amount": to_text(chunk.get("amount")),
                    "doc": to_text(chunk.get("doc_text") or chunk.get("doc_html")),
                    "source": "hi_product",
                }
            )

        items.append(
            {
                "product_id": product_id,
                "product_name": to_text(product.get("name")) or product_id,
                "dosage": dosage,
                "relationship_doc": doc_text(relationship_doc),
                "ingredient_docs": ingredient_docs,
                "formulation": product.get("formulation") or [],
            }
        )

    return items


def _build_baseline_remedies(session: dict) -> list[dict]:
    health_issue = session.get("health_issue") or {}
    remedy_ids = health_issue.get("baseline_remedy_ids") or []
    baseline_docs = health_issue.get("baseline_remedy_docs") or []
    baseline_doc_by_id = {doc.get("remedy_id"): doc for doc in baseline_docs if doc.get("remedy_id")}

    remedies_by_id = {r.get("id"): r for r in _fetch_by_ids("remedies", remedy_ids)}

    items: list[dict] = []
    for remedy_id in remedy_ids:
        remedy = remedies_by_id.get(remedy_id) or {}
        relationship_doc = baseline_doc_by_id.get(remedy_id) or {}
        items.append(
            {
                "remedy_id": remedy_id,
                "remedy_name": to_text(remedy.get("name")) or remedy_id,
                "instructions": to_text(remedy.get("instructions")),
                "duration": to_text(remedy.get("duration")),
                "action_type": to_text(remedy.get("action_type")),
                "relationship_doc": doc_text(relationship_doc),
            }
        )

    return items


def _build_health_issue_foods(session: dict) -> dict:
    """
    HealthIssue ↔ Food links only (NOT symptom-food).
    """
    health_issue = session.get("health_issue") or {}
    include_links = health_issue.get("foods_to_include") or []
    avoid_links = health_issue.get("foods_to_avoid") or []

    foods_by_id = {f.get("id"): f for f in _get_dataset("foods") if f.get("id")}

    def _priority(raw: Any) -> int:
        if raw is None:
            return 5
        if isinstance(raw, int):
            return raw
        try:
            return int(raw)
        except (TypeError, ValueError):
            return 5

    def _materialize(links: list[dict]) -> list[dict]:
        items: list[dict] = []
        for link in links:
            food_id = to_text(link.get("food_id"))
            if not food_id:
                continue
            food = foods_by_id.get(food_id) or {}
            if not food:
                continue

            items.append(
                {
                    "food_id": food_id,
                    "food_name": to_text(food.get("name")) or food_id,
                    "reason": to_text(link.get("reason")),
                    "notes": to_text(link.get("notes")),
                    "priority": _priority(link.get("priority")),
                    "relationship_doc": doc_text(link),
                    "food_overview": to_text(food.get("overview") or food.get("content_text")),
                    "benefits": food.get("benefits") or [],
                    "risks": food.get("risks") or [],
                }
            )

        items.sort(key=lambda x: x.get("priority", 5))
        return items

    return {
        "foods_to_include": _materialize(include_links),
        "foods_to_avoid": _materialize(avoid_links),
    }


def _build_symptom_targeted(session: dict) -> list[dict]:
    confirmed_symptoms = session.get("confirmed_symptoms") or []
    health_issue = session.get("health_issue") or {}
    disease_id = health_issue.get("id")

    disease_symptoms = _get_dataset("disease_symptoms")
    disease_symptom_map = {
        link.get("symptom_id"): link
        for link in disease_symptoms
        if link.get("disease_id") == disease_id and link.get("symptom_id")
    }

    symptoms_dataset = _get_dataset("symptoms")
    symptoms_by_id = {s.get("id"): s for s in symptoms_dataset if s.get("id")}

    products_by_id = {p.get("id"): p for p in _get_dataset("products") if p.get("id")}
    remedies_by_id = {r.get("id"): r for r in _get_dataset("remedies") if r.get("id")}
    question_decisions_by_symptom = question_product_decisions_by_symptom(session)

    results: list[dict] = []

    for symptom in confirmed_symptoms:
        symptom_id = symptom.get("id")
        db_symptom = symptoms_by_id.get(symptom_id) or {}
        merged_symptom = {**db_symptom, **symptom}
        symptom_name = to_text(merged_symptom.get("name")) or "Unknown Symptom"
        ds_link = disease_symptom_map.get(symptom_id) or {}

        product_map: dict[str, dict] = {}

        # Route: Symptom<->Product (direct route on symptom)
        for link in merged_symptom.get("linked_products") or []:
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

        # Route: HI<->Symptom_Rec_Products (HI->Symptom->Product chunks)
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

        # Route: Question branch -> Product decisions (yes/no actions)
        for decision in question_decisions_by_symptom.get(symptom_id, []):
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

            question_dosage = to_text(decision.get("dosage"))
            if question_dosage:
                entry["dosage"] = pick_higher_dosage(entry.get("dosage"), question_dosage)
                if entry["dosage"] == question_dosage:
                    entry["dosage_source"] = "question_decision"

            question_reason = to_text(decision.get("reason") or decision.get("question_text"))
            if question_reason:
                existing_reason = to_text(entry.get("question_product_doc"))
                if not existing_reason:
                    entry["question_product_doc"] = question_reason
                elif question_reason.lower() not in existing_reason.lower():
                    entry["question_product_doc"] = f"{existing_reason} {question_reason}".strip()

        symptom_products = list(product_map.values())

        remedy_map: dict[str, dict] = {}

        # Direct symptom-remedy route
        for link in merged_symptom.get("linked_remedies") or []:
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

        # HI symptom remedy route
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

        results.append(
            {
                "symptom_id": symptom_id,
                "symptom_name": symptom_name,
                "symptom_overview": to_text(merged_symptom.get("overview")),
                "symptom_detailed_overview": to_text(
                    merged_symptom.get("content_text") or merged_symptom.get("content_html")
                ),
                "user_context": to_text(merged_symptom.get("user_context")),
                "relationship_doc": doc_text(ds_link),
                "recommended_products": symptom_products,
                "recommended_remedies": list(remedy_map.values()),
            }
        )

    return results


def _build_safety_footer(session: dict) -> dict:
    health_issue = session.get("health_issue") or {}
    red_flag_ids = health_issue.get("red_flag_ids") or []
    red_flags = _fetch_by_ids("red_flags", red_flag_ids)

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
        "default_safety_message": "If you experience severe or worsening symptoms, seek medical care.",
    }


def build_health_issue_recommendations(session: dict) -> dict:
    safety = _build_safety_footer(session)
    context = _build_context_anchor(session)
    logic = _build_logic_bridge(session)
    baseline_products = _build_baseline_products(session)
    symptom_targeted = _build_symptom_targeted(session)
    remedies = _build_baseline_remedies(session)
    foods = _build_health_issue_foods(session)

    return {
        "layer_1_context": context,
        "layer_2_logic": logic,
        "layer_3_recommendations": {
            "baseline_products": baseline_products,
            "symptom_targeted": symptom_targeted,
            "remedies": remedies,
            "foods": foods,
        },
        "layer_4_safety": safety,
    }