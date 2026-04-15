"""
Standalone data fetchers for recommendation builders.
Avoids circular imports between symptom.py and service.py.
"""

import logging
from typing import Any

from ....orchestrator import get_orchestrator

logger = logging.getLogger(__name__)


def _normalize_priority(value: Any, default: int) -> int:
    if value is None:
        return default
    if isinstance(value, int):
        return value
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def get_symptom_foods(symptom_ids: list[str]) -> tuple[list[dict], list[dict]]:
    """
    Get foods that help or worsen specific symptoms.
    Returns (helping_foods, worsening_foods).
    Uses a junction table (e.g., symptom_foods) to fetch links.
    """
    if not symptom_ids:
        return [], []

    orchestrator = get_orchestrator()
    foods_dataset = orchestrator.get_dataset("foods") or []
    foods_map = {f.get("id"): f for f in foods_dataset if f.get("id")}
    helping_foods = []
    worsening_foods = []

    rows = []
    for symptom_id in symptom_ids:
        rows.extend(orchestrator.get_related("food_symptoms", "symptom_id", symptom_id))

    if not rows:
        logger.info("No symptom-food links found for symptom_ids=%s", symptom_ids)
        return [], []

    for link in rows:
        food_id = link.get("food_id")
        if not food_id:
            continue
        food = foods_map.get(food_id)
        if not food:
            continue
        if food.get("status") != "published":
            continue

        food_copy = dict(food)
        food_copy["_link_data"] = {
            "reason": _clean_text(link.get("reason")),
            "priority": _normalize_priority(link.get("priority"), 5),
            "notes": _clean_text(link.get("notes")),
            "doc_text": _clean_text(link.get("doc_text")),
        }

        rel_type = _clean_text(link.get("relationship_type")).lower()
        # Use 'helps' for include, 'worsens' for avoid
        if rel_type == "helps":
            if food_copy["id"] not in [f["id"] for f in helping_foods]:
                helping_foods.append(food_copy)
        elif rel_type == "worsens":
            if food_copy["id"] not in [f["id"] for f in worsening_foods]:
                worsening_foods.append(food_copy)

    helping_foods.sort(key=lambda x: _normalize_priority(x.get("_link_data", {}).get("priority"), 5))
    worsening_foods.sort(key=lambda x: _normalize_priority(x.get("_link_data", {}).get("priority"), 5))

    logger.info(f"Returning {len(helping_foods)} helping foods and {len(worsening_foods)} worsening foods")
    return helping_foods, worsening_foods


def get_red_flags_by_ids(red_flag_ids: list[str]) -> list[dict]:
    if not red_flag_ids:
        return []
    try:
        orchestrator = get_orchestrator()
        red_flags = orchestrator.get_dataset("red_flags")
        wanted = set(red_flag_ids)
        return [flag for flag in red_flags if flag.get("id") in wanted]
    except Exception as e:
        logger.error(f"Get red flags error: {e}")
        return []
