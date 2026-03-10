# backend/app/services/chat/recommendation_builder.py
"""
Route-driven recommendation builder.

Implements the recommendation behavior described in
`docs/Rules/Recommendation system rules.md`:
- preserve disease + confirmed symptom context
- separate baseline vs symptom-targeted recommendations
- use HI<->Symptom<->Product dosage when available
- resolve overlaps by choosing higher dosage
- preload follow-up context strictly from required routes
"""

from __future__ import annotations

import logging
import re

from ..llm_router import _fetch_by_ids, _get_dataset

logger = logging.getLogger(__name__)


# =============================================================================
# HELPERS
# =============================================================================


def _to_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _parse_dosage_value(dosage: object) -> float:
    """Extract numeric value from dosage text for comparison."""
    text = _to_text(dosage)
    if not text:
        return 0.0
    numbers = re.findall(r"[\d.]+", text)
    if not numbers:
        return 0.0
    values: list[float] = []
    for n in numbers:
        try:
            values.append(float(n))
        except ValueError:
            continue
    return max(values) if values else 0.0


def _pick_higher_dosage(existing: object, candidate: object) -> str:
    existing_text = _to_text(existing)
    candidate_text = _to_text(candidate)
    if not candidate_text:
        return existing_text
    if not existing_text:
        return candidate_text
    if _parse_dosage_value(candidate_text) > _parse_dosage_value(existing_text):
        return candidate_text
    return existing_text


def _doc_text(doc: dict) -> str:
    return _to_text(doc.get("doc_text") or doc.get("doc_html"))


def _merge_ingredient_docs(target: list[dict], docs: list[dict], source: str) -> None:
    seen = {
        (
            _to_text(item.get("ingredient")).lower(),
            _to_text(item.get("amount")).lower(),
            _to_text(item.get("doc")).lower(),
            _to_text(item.get("source")).lower(),
        )
        for item in target
    }
    for raw in docs:
        item = {
            "ingredient": _to_text(raw.get("ingredient")),
            "amount": _to_text(raw.get("amount")),
            "doc": _to_text(raw.get("doc") or raw.get("doc_text") or raw.get("doc_html")),
            "source": source,
        }
        key = (
            item["ingredient"].lower(),
            item["amount"].lower(),
            item["doc"].lower(),
            item["source"].lower(),
        )
        if not any(key):
            continue
        if key in seen:
            continue
        target.append(item)
        seen.add(key)


def _chunk_ingredient_docs(chunk: dict, source: str) -> list[dict]:
    docs: list[dict] = []
    for ing in chunk.get("ingredients") or []:
        docs.append(
            {
                "ingredient": _to_text(ing.get("ingredient")),
                "amount": _to_text(ing.get("amount")),
                "doc": _to_text(ing.get("doc_text") or ing.get("doc_html")),
                "source": source,
            }
        )
    return docs


def _question_product_decisions_by_symptom(session: dict) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for raw in session.get("question_product_decisions") or []:
        if not isinstance(raw, dict):
            continue
        symptom_id = _to_text(raw.get("symptom_id"))
        product_id = _to_text(raw.get("product_id"))
        if not symptom_id or not product_id:
            continue
        grouped.setdefault(symptom_id, []).append(
            {
                "symptom_id": symptom_id,
                "symptom_name": _to_text(raw.get("symptom_name")),
                "question_id": _to_text(raw.get("question_id")),
                "question_text": _to_text(raw.get("question_text")),
                "answer": _to_text(raw.get("answer")),
                "product_id": product_id,
                "dosage": _to_text(raw.get("dosage")),
                "reason": _to_text(raw.get("reason")),
            }
        )
    return grouped


# =============================================================================
# LAYER 1 - CONTEXT ANCHOR
# =============================================================================


def _build_context_anchor(session: dict) -> dict:
    health_issue = session.get("health_issue") or {}
    return {
        "condition_id": health_issue.get("id"),
        "condition_name": health_issue.get("name", "your condition"),
        "brief_summary": _to_text(health_issue.get("overview")),
        "detailed_summary": _to_text(health_issue.get("content_text") or health_issue.get("content_html")),
    }


# =============================================================================
# LAYER 2 - LOGIC BRIDGE (NO EXTRA GENERATION)
# =============================================================================


def _build_logic_bridge(session: dict) -> dict:
    confirmed_symptoms = session.get("confirmed_symptoms") or []
    symptom_names = [_to_text(s.get("name")) for s in confirmed_symptoms if _to_text(s.get("name"))]
    return {
        "confirmed_symptom_names": symptom_names,
        "symptom_count": len(symptom_names),
    }


# =============================================================================
# LAYER 3A - BASELINE PRODUCTS
# =============================================================================


def _build_baseline_products_layer(session: dict) -> list[dict]:
    health_issue = session.get("health_issue") or {}
    product_ids = health_issue.get("baseline_product_ids") or []
    baseline_docs = health_issue.get("baseline_product_docs") or []
    baseline_doc_by_id = {doc.get("product_id"): doc for doc in baseline_docs if doc.get("product_id")}

    products_by_id = {p.get("id"): p for p in _fetch_by_ids("products", product_ids)}

    items: list[dict] = []
    for product_id in product_ids:
        product = products_by_id.get(product_id) or {}
        relationship_doc = baseline_doc_by_id.get(product_id) or {}

        dosage = _to_text(
            relationship_doc.get("dosage")
            or product.get("recommended_dosage")
            or product.get("dosage_amount")
        )

        ingredient_docs: list[dict] = []
        for chunk in relationship_doc.get("ingredient_chunks") or []:
            ingredient_docs.append(
                {
                    "ingredient": _to_text(chunk.get("ingredient")),
                    "amount": _to_text(chunk.get("amount")),
                    "doc": _to_text(chunk.get("doc_text") or chunk.get("doc_html")),
                    "source": "hi_product",
                }
            )

        items.append(
            {
                "product_id": product_id,
                "product_name": _to_text(product.get("name")) or product_id,
                "dosage": dosage,
                "relationship_doc": _doc_text(relationship_doc),
                "ingredient_docs": ingredient_docs,
                "formulation": product.get("formulation") or [],
            }
        )

    return items


# =============================================================================
# LAYER 3B - SYMPTOM-TARGETED PRODUCTS / REMEDIES
# =============================================================================


def _build_symptom_targeted_layer(session: dict) -> list[dict]:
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
    question_decisions_by_symptom = _question_product_decisions_by_symptom(session)

    results: list[dict] = []

    for symptom in confirmed_symptoms:
        symptom_id = symptom.get("id")
        db_symptom = symptoms_by_id.get(symptom_id) or {}
        merged_symptom = {**db_symptom, **symptom}
        symptom_name = _to_text(merged_symptom.get("name")) or "Unknown Symptom"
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
                    "product_name": _to_text(product.get("name")) or product_id,
                    "dosage": _to_text(product.get("recommended_dosage") or product.get("dosage_amount")),
                    "direct_symptom_product_doc": "",
                    "hi_symptom_product_doc": "",
                    "question_product_doc": "",
                    "dosage_source": "product",
                    "ingredient_docs": [],
                },
            )

            direct_doc = _doc_text(link)
            if direct_doc and not entry["direct_symptom_product_doc"]:
                entry["direct_symptom_product_doc"] = direct_doc

            link_dosage = _to_text(link.get("dosage"))
            if link_dosage:
                entry["dosage"] = _pick_higher_dosage(entry["dosage"], link_dosage)
                if entry["dosage"] == link_dosage:
                    entry["dosage_source"] = "symptom_product"

            _merge_ingredient_docs(entry["ingredient_docs"], link.get("ingredient_docs") or [], "symptom_product")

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
                    "product_name": _to_text(product.get("name")) or product_id,
                    "dosage": _to_text(product.get("recommended_dosage") or product.get("dosage_amount")),
                    "direct_symptom_product_doc": "",
                    "hi_symptom_product_doc": "",
                    "question_product_doc": "",
                    "dosage_source": "product",
                    "ingredient_docs": [],
                },
            )

            # HI route dosage is preferred source for symptom recommendations.
            hi_dosage = _to_text(chunk.get("dosage"))
            if hi_dosage:
                if entry.get("dosage_source") == "hi_symptom_product":
                    entry["dosage"] = _pick_higher_dosage(entry["dosage"], hi_dosage)
                else:
                    # HI->Symptom->Product dosage is the primary source for symptom products.
                    entry["dosage"] = hi_dosage
                entry["dosage_source"] = "hi_symptom_product"

            hi_doc = _doc_text(chunk)
            if hi_doc and not entry["hi_symptom_product_doc"]:
                entry["hi_symptom_product_doc"] = hi_doc

            _merge_ingredient_docs(
                entry["ingredient_docs"],
                _chunk_ingredient_docs(chunk, "hi_symptom_product"),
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
                    "product_name": _to_text(product.get("name")) or product_id,
                    "dosage": _to_text(product.get("recommended_dosage") or product.get("dosage_amount")),
                    "direct_symptom_product_doc": "",
                    "hi_symptom_product_doc": "",
                    "question_product_doc": "",
                    "dosage_source": "product",
                    "ingredient_docs": [],
                },
            )

            question_dosage = _to_text(decision.get("dosage"))
            if question_dosage:
                entry["dosage"] = _pick_higher_dosage(entry.get("dosage"), question_dosage)
                if entry["dosage"] == question_dosage:
                    entry["dosage_source"] = "question_decision"

            question_reason = _to_text(decision.get("reason") or decision.get("question_text"))
            if question_reason:
                existing_reason = _to_text(entry.get("question_product_doc"))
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
                    "remedy_name": _to_text(remedy.get("name")) or remedy_id,
                    "instructions": _to_text(remedy.get("instructions")),
                    "duration": _to_text(remedy.get("duration")),
                    "doc": "",
                    "doc_source": "",
                },
            )

            direct_doc = _doc_text(link)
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
                    "remedy_name": _to_text(remedy.get("name")) or remedy_id,
                    "instructions": _to_text(remedy.get("instructions")),
                    "duration": _to_text(remedy.get("duration")),
                    "doc": "",
                    "doc_source": "",
                },
            )

            hi_doc = _doc_text(chunk)
            if hi_doc:
                entry["doc"] = hi_doc
                entry["doc_source"] = "hi_symptom_remedy"

        results.append(
            {
                "symptom_id": symptom_id,
                "symptom_name": symptom_name,
                "symptom_overview": _to_text(merged_symptom.get("overview")),
                "symptom_detailed_overview": _to_text(
                    merged_symptom.get("content_text") or merged_symptom.get("content_html")
                ),
                "user_context": _to_text(merged_symptom.get("user_context")),
                "relationship_doc": _doc_text(ds_link),
                "recommended_products": symptom_products,
                "recommended_remedies": list(remedy_map.values()),
            }
        )

    return results


# =============================================================================
# LAYER 3C - BASELINE REMEDIES
# =============================================================================


def _build_remedies_layer(session: dict) -> list[dict]:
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
                "remedy_name": _to_text(remedy.get("name")) or remedy_id,
                "instructions": _to_text(remedy.get("instructions")),
                "duration": _to_text(remedy.get("duration")),
                "action_type": _to_text(remedy.get("action_type")),
                "relationship_doc": _doc_text(relationship_doc),
            }
        )

    return items


# =============================================================================
# LAYER 3D - HEALTH ISSUE FOODS (HI ↔ FOOD ONLY)
# =============================================================================


def _build_health_issue_foods_layer(session: dict) -> dict:
    """
    HealthIssue ↔ Food links only (NOT symptom-food yet).

    Returns:
      {
        "foods_to_include": [...],
        "foods_to_avoid": [...]
      }
    """
    health_issue = session.get("health_issue") or {}
    include_links = health_issue.get("foods_to_include") or []
    avoid_links = health_issue.get("foods_to_avoid") or []

    foods_by_id = {f.get("id"): f for f in _get_dataset("foods") if f.get("id")}

    def _priority(raw: object) -> int:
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
            food_id = _to_text(link.get("food_id"))
            if not food_id:
                continue
            food = foods_by_id.get(food_id) or {}
            if not food:
                continue

            items.append(
                {
                    "food_id": food_id,
                    "food_name": _to_text(food.get("name")) or food_id,
                    "reason": _to_text(link.get("reason")),
                    "notes": _to_text(link.get("notes")),
                    "priority": _priority(link.get("priority")),
                    "relationship_doc": _doc_text(link),
                    "food_overview": _to_text(food.get("overview") or food.get("content_text")),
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


# =============================================================================
# LAYER 4 - SAFETY FOOTER
# =============================================================================


def _build_safety_footer(session: dict) -> dict:
    health_issue = session.get("health_issue") or {}
    red_flag_ids = health_issue.get("red_flag_ids") or []
    red_flags = _fetch_by_ids("red_flags", red_flag_ids)

    warnings = []
    for rf in red_flags:
        message = _to_text(rf.get("message"))
        if not message:
            continue
        warnings.append(
            {
                "urgency": _to_text(rf.get("urgency")),
                "message": message,
            }
        )

    return {
        "has_red_flags": bool(warnings),
        "red_flags": warnings,
        "default_safety_message": "If you experience severe or worsening symptoms, seek medical care.",
    }


# =============================================================================
# MAIN BUILDER
# =============================================================================


def build_recommendation_panel(session: dict) -> dict:
    safety = _build_safety_footer(session)
    context = _build_context_anchor(session)
    logic = _build_logic_bridge(session)
    baseline_products = _build_baseline_products_layer(session)
    symptom_targeted = _build_symptom_targeted_layer(session)
    remedies = _build_remedies_layer(session)
    foods = _build_health_issue_foods_layer(session)  # ✅ ADDED

    return {
        "layer_1_context": context,
        "layer_2_logic": logic,
        "layer_3_recommendations": {
            "baseline_products": baseline_products,
            "symptom_targeted": symptom_targeted,
            "remedies": remedies,
            "foods": foods,  # ✅ ADDED
        },
        "layer_4_safety": safety,
    }


# =============================================================================
# TEXT FORMATTER
# =============================================================================


def _compute_product_overlap(baseline_products: list[dict], symptom_targeted: list[dict]) -> dict[str, dict]:
    overlap: dict[str, dict] = {}

    for product in baseline_products:
        pid = product.get("product_id")
        if not pid:
            continue
        entry = overlap.setdefault(pid, {"dosages": [], "symptoms": []})
        entry["dosages"].append((_to_text(product.get("dosage")), "baseline"))

    for symptom_item in symptom_targeted:
        symptom_name = _to_text(symptom_item.get("symptom_name"))
        for product in symptom_item.get("recommended_products") or []:
            pid = product.get("product_id")
            if not pid:
                continue
            entry = overlap.setdefault(pid, {"dosages": [], "symptoms": []})
            entry["dosages"].append((_to_text(product.get("dosage")), symptom_name))
            if symptom_name and symptom_name not in entry["symptoms"]:
                entry["symptoms"].append(symptom_name)

    return overlap


def _get_resolved_dosage(product_id: str, default_dosage: object, overlap_map: dict[str, dict]) -> str:
    default_text = _to_text(default_dosage)
    entry = overlap_map.get(product_id) or {}
    dosages = entry.get("dosages") or []
    if not dosages:
        return default_text

    best = default_text
    best_value = _parse_dosage_value(best)
    for dosage_text, _source in dosages:
        candidate = _to_text(dosage_text)
        value = _parse_dosage_value(candidate)
        if value > best_value:
            best = candidate
            best_value = value
    return best


def format_recommendation_as_text(panel: dict) -> str:
    lines: list[str] = []

    context = panel.get("layer_1_context") or {}
    logic = panel.get("layer_2_logic") or {}
    recommendations = panel.get("layer_3_recommendations") or {}
    safety = panel.get("layer_4_safety") or {}

    condition_name = _to_text(context.get("condition_name")) or "your condition"
    condition_id = _to_text(context.get("condition_id"))
    condition_overview = _to_text(context.get("brief_summary"))
    condition_link = f"/health-issues/{condition_id}" if condition_id else ""

    baseline_products = recommendations.get("baseline_products") or []
    baseline_remedies = recommendations.get("remedies") or []
    symptom_targeted = recommendations.get("symptom_targeted") or []
    foods_block = recommendations.get("foods") or {}
    foods_to_include = foods_block.get("foods_to_include") or []
    foods_to_avoid = foods_block.get("foods_to_avoid") or []

    overlap_map = _compute_product_overlap(baseline_products, symptom_targeted)

    lines.append("**PRESCRIPTION**")
    lines.append("")
    lines.append(
        f"**Health Issue:** [{condition_name}]({condition_link})"
        if condition_link
        else f"**Health Issue:** {condition_name}"
    )
    if condition_overview:
        lines.append(condition_overview)

    confirmed_symptoms = logic.get("confirmed_symptom_names") or []
    if confirmed_symptoms:
        lines.append("")
        lines.append(f"**Confirmed Symptoms:** {', '.join(confirmed_symptoms)}")

    if safety.get("has_red_flags"):
        lines.append("")
        lines.append("**Important Safety Information**")
        for rf in safety.get("red_flags") or []:
            msg = _to_text(rf.get("message"))
            if msg:
                lines.append(f"- {msg}")

    item_no = 1

    if baseline_products:
        lines.append("")
        lines.append("**Baseline Products / Remedies (Condition-Level)**")
        for product in baseline_products:
            product_id = _to_text(product.get("product_id"))
            product_name = _to_text(product.get("product_name")) or product_id
            link = f"/products/{product_id}" if product_id else ""
            dosage = _get_resolved_dosage(product_id, product.get("dosage"), overlap_map)
            overlap_symptoms = overlap_map.get(product_id, {}).get("symptoms") or []

            lines.append(
                f"{item_no}. [**{product_name}**]({link})" if link else f"{item_no}. **{product_name}**"
            )
            if dosage:
                lines.append(f"   **Dosage:** {dosage}")
            if overlap_symptoms:
                lines.append(f"   **Also for symptoms:** {', '.join(overlap_symptoms)}")
            item_no += 1

    if baseline_remedies:
        if not baseline_products:
            lines.append("")
            lines.append("**Baseline Products / Remedies (Condition-Level)**")
        for remedy in baseline_remedies:
            remedy_id = _to_text(remedy.get("remedy_id"))
            remedy_name = _to_text(remedy.get("remedy_name")) or remedy_id
            link = f"/remedies/{remedy_id}" if remedy_id else ""
            instructions = _to_text(remedy.get("instructions"))
            duration = _to_text(remedy.get("duration"))

            lines.append(
                f"{item_no}. [**{remedy_name}**]({link})" if link else f"{item_no}. **{remedy_name}**"
            )
            if instructions:
                lines.append(f"   **Instructions:** {instructions}")
            if duration:
                lines.append(f"   **Duration:** {duration}")
            item_no += 1

    shown_products = {_to_text(p.get("product_id")) for p in baseline_products if _to_text(p.get("product_id"))}
    shown_remedies: set[str] = set()

    if symptom_targeted:
        lines.append("")
        lines.append("**Symptom-Targeted Recommendations**")

    for symptom_item in symptom_targeted:
        symptom_name = _to_text(symptom_item.get("symptom_name"))
        symptom_id = _to_text(symptom_item.get("symptom_id"))
        symptom_link = f"/symptoms/{symptom_id}" if symptom_id else ""
        hi_symptom_doc = _to_text(symptom_item.get("relationship_doc"))
        products = symptom_item.get("recommended_products") or []
        remedies = symptom_item.get("recommended_remedies") or []

        available_products = [p for p in products if _to_text(p.get("product_id")) not in shown_products]
        available_remedies = [r for r in remedies if _to_text(r.get("remedy_id")) not in shown_remedies]

        if not available_products and not available_remedies:
            continue

        lines.append("")
        lines.append(
            f"**Symptom:** [{symptom_name}]({symptom_link})" if symptom_link else f"**Symptom:** {symptom_name}"
        )
        if hi_symptom_doc:
            lines.append(hi_symptom_doc)

        for product in available_products:
            product_id = _to_text(product.get("product_id"))
            product_name = _to_text(product.get("product_name")) or product_id
            link = f"/products/{product_id}" if product_id else ""
            dosage = _get_resolved_dosage(product_id, product.get("dosage"), overlap_map)
            overlap_symptoms = overlap_map.get(product_id, {}).get("symptoms") or []

            lines.append(
                f"{item_no}. [**{product_name}**]({link})" if link else f"{item_no}. **{product_name}**"
            )
            if dosage:
                lines.append(f"   **Dosage:** {dosage}")
            if overlap_symptoms:
                lines.append(f"   **For symptoms:** {', '.join(overlap_symptoms)}")

            relationship_doc = _to_text(
                product.get("question_product_doc")
                or product.get("hi_symptom_product_doc")
                or product.get("direct_symptom_product_doc")
            )
            if relationship_doc:
                lines.append(f"   **Why this was selected:** {relationship_doc[:220]}")

            ingredient_docs = product.get("ingredient_docs") or []
            for ing in ingredient_docs[:3]:
                ing_name = _to_text(ing.get("ingredient"))
                ing_doc = _to_text(ing.get("doc"))
                if ing_name and ing_doc:
                    lines.append(f"   - **{ing_name}:** {ing_doc[:220]}")

            shown_products.add(product_id)
            item_no += 1

        for remedy in available_remedies:
            remedy_id = _to_text(remedy.get("remedy_id"))
            remedy_name = _to_text(remedy.get("remedy_name")) or remedy_id
            link = f"/remedies/{remedy_id}" if remedy_id else ""
            instructions = _to_text(remedy.get("instructions"))
            duration = _to_text(remedy.get("duration"))
            doc = _to_text(remedy.get("doc"))

            lines.append(
                f"{item_no}. [**{remedy_name}**]({link})" if link else f"{item_no}. **{remedy_name}**"
            )
            if instructions:
                lines.append(f"   **Instructions:** {instructions}")
            if duration:
                lines.append(f"   **Duration:** {duration}")
            if doc:
                lines.append(f"   **How it helps:** {doc[:220]}")

            shown_remedies.add(remedy_id)
            item_no += 1

    # ✅ ADDED: foods block (HI ↔ Food only)
    if foods_to_include:
        lines.append("")
        lines.append("**Foods to Include**")
        for food in foods_to_include:
            food_name = _to_text(food.get("food_name"))
            food_id = _to_text(food.get("food_id"))
            link = f"/foods/{food_id}" if food_id else ""
            reason = _to_text(food.get("reason")) or _to_text(food.get("food_overview"))
            lines.append(f"- [{food_name}]({link}): {reason}" if link else f"- {food_name}: {reason}")

    if foods_to_avoid:
        lines.append("")
        lines.append("**Foods to Avoid**")
        for food in foods_to_avoid:
            food_name = _to_text(food.get("food_name"))
            food_id = _to_text(food.get("food_id"))
            link = f"/foods/{food_id}" if food_id else ""
            reason = _to_text(food.get("reason")) or _to_text(food.get("food_overview"))
            lines.append(f"- [{food_name}]({link}): {reason}" if link else f"- {food_name}: {reason}")

    if not safety.get("has_red_flags") and safety.get("default_safety_message"):
        lines.append("")
        lines.append(f"_{_to_text(safety.get('default_safety_message'))}_")

    return "\n".join(lines).strip()


# =============================================================================
# FOLLOW-UP DATA CONTEXT BUILDER
# =============================================================================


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
            "dosage": _to_text(entry.get("dosage")),
            "dosage_source": "symptom_product",
            "direct_doc": _to_text(entry.get("doc")),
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
        hi_dosage = _to_text(entry.get("dosage"))
        if hi_dosage:
            if current.get("dosage_source") == "hi_symptom_product":
                current["dosage"] = _pick_higher_dosage(current.get("dosage"), hi_dosage)
            else:
                # HI->Symptom->Product dosage is the primary source in follow-up context.
                current["dosage"] = hi_dosage
            current["dosage_source"] = "hi_symptom_product"
        current["hi_doc"] = _to_text(entry.get("doc")) or current.get("hi_doc", "")
        _merge_ingredient_docs(current["ingredient_docs"], entry.get("ingredient_docs") or [], "hi_symptom_product")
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
        question_dosage = _to_text(entry.get("dosage"))
        if question_dosage:
            current["dosage"] = _pick_higher_dosage(current.get("dosage"), question_dosage)
            if current["dosage"] == question_dosage:
                current["dosage_source"] = "question_decision"

        question_doc = _to_text(entry.get("doc"))
        if question_doc:
            existing_question_doc = _to_text(current.get("question_doc"))
            if not existing_question_doc:
                current["question_doc"] = question_doc
            elif question_doc.lower() not in existing_question_doc.lower():
                current["question_doc"] = f"{existing_question_doc} {question_doc}".strip()

        merged[pid] = current

    result: list[dict] = []
    for pid, entry in merged.items():
        product = products_by_id.get(pid) or {}
        fallback_dosage = _to_text(product.get("recommended_dosage") or product.get("dosage_amount"))
        entry["dosage"] = entry.get("dosage") or fallback_dosage
        if not entry.get("product_name"):
            entry["product_name"] = _to_text(product.get("name")) or pid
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
            "doc": _to_text(entry.get("doc")),
            "doc_source": "symptom_remedy",
        }

    for entry in hi_relationships:
        rid = entry.get("remedy_id")
        if not rid:
            continue
        merged[rid] = {
            "remedy_id": rid,
            "remedy_name": entry.get("remedy_name") or merged.get(rid, {}).get("remedy_name"),
            "doc": _to_text(entry.get("doc")) or merged.get(rid, {}).get("doc", ""),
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
    question_decisions_by_symptom = _question_product_decisions_by_symptom(session)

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
                "product_name": _to_text(product.get("name")) or product_id,
                "product_overview": _to_text(product.get("overview") or product.get("content_text")),
                "formulation": product.get("formulation") or [],
                "recommended_dosage": _to_text(doc.get("dosage") or product.get("recommended_dosage")),
                "directions": _to_text(product.get("directions")),
                "duration_of_use": _to_text(product.get("duration_of_use")),
                "warnings": product.get("warnings") or [],
                "hi_product_doc": _doc_text(doc),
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
                "remedy_name": _to_text(remedy.get("name")) or remedy_id,
                "instructions": _to_text(remedy.get("instructions")),
                "duration": _to_text(remedy.get("duration")),
                "action_type": _to_text(remedy.get("action_type")),
                "hi_remedy_doc": _doc_text(doc),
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
                    "product_name": _to_text(product.get("name")) or product_id,
                    "dosage": _to_text(link.get("dosage")),
                    "doc": _doc_text(link),
                    "ingredient_docs": [
                        {
                            "ingredient": _to_text(ing.get("ingredient")),
                            "amount": _to_text(ing.get("amount")),
                            "doc": _to_text(ing.get("doc_text") or ing.get("doc_html")),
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
                    "product_name": _to_text(product.get("name")) or product_id,
                    "dosage": _to_text(chunk.get("dosage")),
                    "doc": _doc_text(chunk),
                    "ingredient_docs": _chunk_ingredient_docs(chunk, "hi_symptom_product"),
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
                    "product_name": _to_text(product.get("name")) or product_id,
                    "dosage": _to_text(decision.get("dosage")),
                    "doc": _to_text(decision.get("reason") or decision.get("question_text")),
                    "ingredient_docs": [],
                    "source": "question_decision",
                    "question_id": _to_text(decision.get("question_id")),
                    "answer": _to_text(decision.get("answer")),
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
                    "remedy_name": _to_text(remedy.get("name")) or remedy_id,
                    "doc": _doc_text(link),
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
                    "remedy_name": _to_text(remedy.get("name")) or remedy_id,
                    "doc": _doc_text(chunk),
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
                "symptom_name": _to_text(merged_symptom.get("name")),
                "symptom_overview": _to_text(merged_symptom.get("overview")),
                "symptom_detailed_overview": _to_text(
                    merged_symptom.get("content_text") or merged_symptom.get("content_html")
                ),
                "user_context": _to_text(merged_symptom.get("user_context")),
                "generated_q_response": _to_text(merged_symptom.get("generated_q_response")),
                "hi_symptom_doc": _doc_text(ds_link),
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
        "name": _to_text(health_issue.get("name")),
        "basic_overview": _to_text(health_issue.get("overview")),
        "detailed_overview": _to_text(health_issue.get("content_text") or health_issue.get("content_html")),
        "severity": _to_text(health_issue.get("severity_class")),
        # ✅ ADDED: HI ↔ Food links for follow-up Q&A
        "foods_to_include": health_issue.get("foods_to_include") or [],
        "foods_to_avoid": health_issue.get("foods_to_avoid") or [],
    }

    return {
        "baseline_products": baseline_product_contexts,
        "baseline_remedies": baseline_remedy_contexts,
        "symptom_contexts": symptom_contexts,
        "health_issue": health_issue_context,
    }
