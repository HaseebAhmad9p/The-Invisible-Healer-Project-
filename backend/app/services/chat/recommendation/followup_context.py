"""
Builds follow-up context for session reload (used by session_manager).
"""

import logging
from typing import Any

from ..llm_router import _get_dataset
from .base import (
    to_text,
    doc_text,
    merge_ingredient_docs,
    chunk_ingredient_docs,
    pick_higher_dosage,
    question_product_decisions_by_symptom,
)

logger = logging.getLogger(__name__)


def _merge_product_relationships(
    direct_relationships: list[dict],
    hi_relationships: list[dict],
    products_by_id: dict[str, dict],
    question_relationships: list[dict] | None = None,
) -> list[dict]:
    merged: dict[str, dict] = {}

    for entry in direct_relationships:
        pid = entry.get("product_id")
        if not pid:
            continue
        merged[pid] = {
            "product_id": pid,
            "product_name": entry.get("product_name"),
            "dosage": to_text(entry.get("dosage")),
            "dosage_source": "symptom_product",
            "direct_doc": to_text(entry.get("doc")),
            "hi_doc": "",
            "question_doc": "",
            "ingredient_docs": list(entry.get("ingredient_docs") or []),
        }

    for entry in hi_relationships:
        pid = entry.get("product_id")
        if not pid:
            continue
        current = merged.get(
            pid,
            {
                "product_id": pid,
                "product_name": entry.get("product_name"),
                "dosage": "",
                "dosage_source": "",
                "direct_doc": "",
                "hi_doc": "",
                "question_doc": "",
                "ingredient_docs": [],
            },
        )
        current["product_name"] = current.get("product_name") or entry.get("product_name")
        hi_dosage = to_text(entry.get("dosage"))
        if hi_dosage:
            if current.get("dosage_source") == "hi_symptom_product":
                current["dosage"] = pick_higher_dosage(current.get("dosage"), hi_dosage)
            else:
                current["dosage"] = hi_dosage
            current["dosage_source"] = "hi_symptom_product"
        current["hi_doc"] = to_text(entry.get("doc")) or current.get("hi_doc", "")
        merge_ingredient_docs(current["ingredient_docs"], entry.get("ingredient_docs") or [], "hi_symptom_product")
        merged[pid] = current

    for entry in question_relationships or []:
        pid = entry.get("product_id")
        if not pid:
            continue
        current = merged.get(
            pid,
            {
                "product_id": pid,
                "product_name": entry.get("product_name"),
                "dosage": "",
                "dosage_source": "",
                "direct_doc": "",
                "hi_doc": "",
                "question_doc": "",
                "ingredient_docs": [],
            },
        )
        current["product_name"] = current.get("product_name") or entry.get("product_name")
        question_dosage = to_text(entry.get("dosage"))
        if question_dosage:
            current["dosage"] = pick_higher_dosage(current.get("dosage"), question_dosage)
            if current["dosage"] == question_dosage:
                current["dosage_source"] = "question_decision"

        question_doc = to_text(entry.get("doc"))
        if question_doc:
            existing_question_doc = to_text(current.get("question_doc"))
            if not existing_question_doc:
                current["question_doc"] = question_doc
            elif question_doc.lower() not in existing_question_doc.lower():
                current["question_doc"] = f"{existing_question_doc} {question_doc}".strip()

        merged[pid] = current

    result: list[dict] = []
    for pid, entry in merged.items():
        product = products_by_id.get(pid) or {}
        fallback_dosage = to_text(product.get("recommended_dosage") or product.get("dosage_amount"))
        entry["dosage"] = entry.get("dosage") or fallback_dosage
        if not entry.get("product_name"):
            entry["product_name"] = to_text(product.get("name")) or pid
        result.append(entry)

    return result


def _merge_remedy_relationships(direct_relationships: list[dict], hi_relationships: list[dict]) -> list[dict]:
    merged: dict[str, dict] = {}

    for entry in direct_relationships:
        rid = entry.get("remedy_id")
        if not rid:
            continue
        merged[rid] = {
            "remedy_id": rid,
            "remedy_name": entry.get("remedy_name"),
            "doc": to_text(entry.get("doc")),
            "doc_source": "symptom_remedy",
        }

    for entry in hi_relationships:
        rid = entry.get("remedy_id")
        if not rid:
            continue
        merged[rid] = {
            "remedy_id": rid,
            "remedy_name": entry.get("remedy_name") or merged.get(rid, {}).get("remedy_name"),
            "doc": to_text(entry.get("doc")) or merged.get(rid, {}).get("doc", ""),
            "doc_source": "hi_symptom_remedy",
        }

    return list(merged.values())


def build_followup_context(session: dict) -> dict:
    """
    Build follow-up context with the exact routes required by the rules:
    1. HI<->Product + Product formulation
    2. HI<->Remedy
    3. Symptom<->Product, HI<->Symptom, HI<->Symptom_Rec_Products
    4. Health issue basic + detailed overviews
    """
    health_issue = session.get("health_issue") or {}
    confirmed_symptoms = session.get("confirmed_symptoms") or []
    disease_id = health_issue.get("id")

    products = _get_dataset("products")
    products_by_id = {p.get("id"): p for p in products if p.get("id")}
    remedies = _get_dataset("remedies")
    remedies_by_id = {r.get("id"): r for r in remedies if r.get("id")}
    symptoms = _get_dataset("symptoms")
    symptoms_by_id = {s.get("id"): s for s in symptoms if s.get("id")}
    question_decisions_by_symptom = question_product_decisions_by_symptom(session)

    # ROUTE 1: HI<->Product + formulation
    baseline_product_contexts: list[dict] = []
    baseline_product_docs = health_issue.get("baseline_product_docs") or []
    baseline_doc_by_id = {doc.get("product_id"): doc for doc in baseline_product_docs if doc.get("product_id")}

    for product_id in health_issue.get("baseline_product_ids") or []:
        product = products_by_id.get(product_id) or {}
        doc = baseline_doc_by_id.get(product_id) or {}
        baseline_product_contexts.append(
            {
                "product_id": product_id,
                "product_name": to_text(product.get("name")) or product_id,
                "product_overview": to_text(product.get("overview") or product.get("content_text")),
                "formulation": product.get("formulation") or [],
                "recommended_dosage": to_text(doc.get("dosage") or product.get("recommended_dosage")),
                "directions": to_text(product.get("directions")),
                "duration_of_use": to_text(product.get("duration_of_use")),
                "warnings": product.get("warnings") or [],
                "hi_product_doc": doc_text(doc),
                "ingredient_chunks": doc.get("ingredient_chunks") or [],
            }
        )

    # ROUTE 2: HI<->Remedy
    baseline_remedy_contexts: list[dict] = []
    baseline_remedy_docs = health_issue.get("baseline_remedy_docs") or []
    baseline_remedy_doc_by_id = {doc.get("remedy_id"): doc for doc in baseline_remedy_docs if doc.get("remedy_id")}

    for remedy_id in health_issue.get("baseline_remedy_ids") or []:
        remedy = remedies_by_id.get(remedy_id) or {}
        doc = baseline_remedy_doc_by_id.get(remedy_id) or {}
        baseline_remedy_contexts.append(
            {
                "remedy_id": remedy_id,
                "remedy_name": to_text(remedy.get("name")) or remedy_id,
                "instructions": to_text(remedy.get("instructions")),
                "duration": to_text(remedy.get("duration")),
                "action_type": to_text(remedy.get("action_type")),
                "hi_remedy_doc": doc_text(doc),
            }
        )

    # ROUTE 3: Symptom context routes
    disease_symptoms = _get_dataset("disease_symptoms")
    disease_symptom_map = {
        link.get("symptom_id"): link
        for link in disease_symptoms
        if link.get("disease_id") == disease_id and link.get("symptom_id")
    }

    symptom_contexts: list[dict] = []
    for symptom in confirmed_symptoms:
        symptom_id = symptom.get("id")
        db_symptom = symptoms_by_id.get(symptom_id) or {}
        merged_symptom = {**db_symptom, **symptom}
        ds_link = disease_symptom_map.get(symptom_id) or {}

        direct_product_relationships: list[dict] = []
        for link in merged_symptom.get("linked_products") or []:
            product_id = link.get("product_id")
            if not product_id:
                continue
            product = products_by_id.get(product_id) or {}
            direct_product_relationships.append(
                {
                    "product_id": product_id,
                    "product_name": to_text(product.get("name")) or product_id,
                    "dosage": to_text(link.get("dosage")),
                    "doc": doc_text(link),
                    "ingredient_docs": [
                        {
                            "ingredient": to_text(ing.get("ingredient")),
                            "amount": to_text(ing.get("amount")),
                            "doc": to_text(ing.get("doc_text") or ing.get("doc_html")),
                            "source": "symptom_product",
                        }
                        for ing in (link.get("ingredient_docs") or [])
                    ],
                    "source": "symptom_product",
                }
            )

        hi_product_relationships: list[dict] = []
        for chunk in ds_link.get("doc_ingredient_chunks") or []:
            product_id = chunk.get("product_id")
            if not product_id:
                continue
            product = products_by_id.get(product_id) or {}
            hi_product_relationships.append(
                {
                    "product_id": product_id,
                    "product_name": to_text(product.get("name")) or product_id,
                    "dosage": to_text(chunk.get("dosage")),
                    "doc": doc_text(chunk),
                    "ingredient_docs": chunk_ingredient_docs(chunk, "hi_symptom_product"),
                    "source": "hi_symptom_product",
                }
            )

        question_product_relationships: list[dict] = []
        for decision in question_decisions_by_symptom.get(symptom_id, []):
            product_id = decision.get("product_id")
            if not product_id:
                continue
            product = products_by_id.get(product_id) or {}
            question_product_relationships.append(
                {
                    "product_id": product_id,
                    "product_name": to_text(product.get("name")) or product_id,
                    "dosage": to_text(decision.get("dosage")),
                    "doc": to_text(decision.get("reason") or decision.get("question_text")),
                    "ingredient_docs": [],
                    "source": "question_decision",
                    "question_id": to_text(decision.get("question_id")),
                    "answer": to_text(decision.get("answer")),
                }
            )

        merged_product_relationships = _merge_product_relationships(
            direct_product_relationships,
            hi_product_relationships,
            products_by_id,
            question_product_relationships,
        )

        direct_remedy_relationships: list[dict] = []
        for link in merged_symptom.get("linked_remedies") or []:
            remedy_id = link.get("remedy_id")
            if not remedy_id:
                continue
            remedy = remedies_by_id.get(remedy_id) or {}
            direct_remedy_relationships.append(
                {
                    "remedy_id": remedy_id,
                    "remedy_name": to_text(remedy.get("name")) or remedy_id,
                    "doc": doc_text(link),
                    "source": "symptom_remedy",
                }
            )

        hi_remedy_relationships: list[dict] = []
        for chunk in ds_link.get("doc_remedy_chunks") or []:
            remedy_id = chunk.get("remedy_id")
            if not remedy_id:
                continue
            remedy = remedies_by_id.get(remedy_id) or {}
            hi_remedy_relationships.append(
                {
                    "remedy_id": remedy_id,
                    "remedy_name": to_text(remedy.get("name")) or remedy_id,
                    "doc": doc_text(chunk),
                    "source": "hi_symptom_remedy",
                }
            )

        merged_remedy_relationships = _merge_remedy_relationships(
            direct_remedy_relationships,
            hi_remedy_relationships,
        )

        symptom_contexts.append(
            {
                "symptom_id": symptom_id,
                "symptom_name": to_text(merged_symptom.get("name")),
                "symptom_overview": to_text(merged_symptom.get("overview")),
                "symptom_detailed_overview": to_text(
                    merged_symptom.get("content_text") or merged_symptom.get("content_html")
                ),
                "user_context": to_text(merged_symptom.get("user_context")),
                "generated_q_response": to_text(merged_symptom.get("generated_q_response")),
                "hi_symptom_doc": doc_text(ds_link),
                "direct_symptom_product_relationships": direct_product_relationships,
                "hi_symptom_product_relationships": hi_product_relationships,
                "question_symptom_product_relationships": question_product_relationships,
                "symptom_product_relationships": merged_product_relationships,
                "direct_symptom_remedy_relationships": direct_remedy_relationships,
                "hi_symptom_remedy_relationships": hi_remedy_relationships,
                "symptom_remedy_relationships": merged_remedy_relationships,
            }
        )

    # ROUTE 4: Health issue overview route (+ foods for follow-up)
    health_issue_context = {
        "id": disease_id,
        "name": to_text(health_issue.get("name")),
        "basic_overview": to_text(health_issue.get("overview")),
        "detailed_overview": to_text(health_issue.get("content_text") or health_issue.get("content_html")),
        "severity": to_text(health_issue.get("severity_class")),
        "foods_to_include": health_issue.get("foods_to_include") or [],
        "foods_to_avoid": health_issue.get("foods_to_avoid") or [],
    }

    return {
        "baseline_products": baseline_product_contexts,
        "baseline_remedies": baseline_remedy_contexts,
        "symptom_contexts": symptom_contexts,
        "health_issue": health_issue_context,
    }