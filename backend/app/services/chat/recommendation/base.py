"""
Shared helper functions for recommendation builders and follow-up context.
"""

from typing import Any, Optional


def to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def parse_dosage_value(dosage: Any) -> float:
    """Extract numeric value from dosage text for comparison."""
    text = to_text(dosage)
    if not text:
        return 0.0
    values: list[float] = []
    current = ""
    for char in text:
        if char.isdigit() or char == ".":
            current += char
            continue
        if current:
            try:
                values.append(float(current))
            except ValueError:
                pass
            current = ""
    if current:
        try:
            values.append(float(current))
        except ValueError:
            pass
    return max(values) if values else 0.0


def pick_higher_dosage(existing: Any, candidate: Any) -> str:
    existing_text = to_text(existing)
    candidate_text = to_text(candidate)
    if not candidate_text:
        return existing_text
    if not existing_text:
        return candidate_text
    if parse_dosage_value(candidate_text) > parse_dosage_value(existing_text):
        return candidate_text
    return existing_text


def doc_text(doc: dict) -> str:
    return to_text(doc.get("doc_text") or doc.get("doc_html"))


def merge_ingredient_docs(target: list[dict], docs: list[dict], source: str) -> None:
    seen = {
        (
            to_text(item.get("ingredient")).lower(),
            to_text(item.get("amount")).lower(),
            to_text(item.get("doc")).lower(),
            to_text(item.get("source")).lower(),
        )
        for item in target
    }
    for raw in docs:
        item = {
            "ingredient": to_text(raw.get("ingredient")),
            "amount": to_text(raw.get("amount")),
            "doc": to_text(raw.get("doc") or raw.get("doc_text") or raw.get("doc_html")),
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


def chunk_ingredient_docs(chunk: dict, source: str) -> list[dict]:
    docs: list[dict] = []
    for ing in chunk.get("ingredients") or []:
        docs.append(
            {
                "ingredient": to_text(ing.get("ingredient")),
                "amount": to_text(ing.get("amount")),
                "doc": to_text(ing.get("doc_text") or ing.get("doc_html")),
                "source": source,
            }
        )
    return docs


def question_product_decisions_by_symptom(session: dict) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for raw in session.get("question_product_decisions") or []:
        if not isinstance(raw, dict):
            continue
        symptom_id = to_text(raw.get("symptom_id"))
        product_id = to_text(raw.get("product_id"))
        if not symptom_id or not product_id:
            continue
        grouped.setdefault(symptom_id, []).append(
            {
                "symptom_id": symptom_id,
                "symptom_name": to_text(raw.get("symptom_name")),
                "question_id": to_text(raw.get("question_id")),
                "question_text": to_text(raw.get("question_text")),
                "answer": to_text(raw.get("answer")),
                "product_id": product_id,
                "dosage": to_text(raw.get("dosage")),
                "reason": to_text(raw.get("reason")),
            }
        )
    return grouped


def compute_product_overlap(baseline_products: list[dict], symptom_targeted: list[dict]) -> dict[str, dict]:
    overlap: dict[str, dict] = {}

    for product in baseline_products:
        pid = product.get("product_id")
        if not pid:
            continue
        entry = overlap.setdefault(pid, {"dosages": [], "symptoms": []})
        entry["dosages"].append((to_text(product.get("dosage")), "baseline"))

    for symptom_item in symptom_targeted:
        symptom_name = to_text(symptom_item.get("symptom_name"))
        for product in symptom_item.get("recommended_products") or []:
            pid = product.get("product_id")
            if not pid:
                continue
            entry = overlap.setdefault(pid, {"dosages": [], "symptoms": []})
            entry["dosages"].append((to_text(product.get("dosage")), symptom_name))
            if symptom_name and symptom_name not in entry["symptoms"]:
                entry["symptoms"].append(symptom_name)

    return overlap


def get_resolved_dosage(product_id: str, default_dosage: Any, overlap_map: dict[str, dict]) -> str:
    default_text = to_text(default_dosage)
    entry = overlap_map.get(product_id) or {}
    dosages = entry.get("dosages") or []
    if not dosages:
        return default_text

    best = default_text
    best_value = parse_dosage_value(best)
    for dosage_text, _source in dosages:
        candidate = to_text(dosage_text)
        value = parse_dosage_value(candidate)
        if value > best_value:
            best = candidate
            best_value = value
    return best
