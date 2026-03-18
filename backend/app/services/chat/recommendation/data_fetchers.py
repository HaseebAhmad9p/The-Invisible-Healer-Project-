"""
Standalone data fetchers for recommendation builders.
Avoids circular imports between symptom.py and service.py.
"""

import logging
from typing import Any

from ....orchestrator import get_orchestrator
from ...storage.supabase_store import get_supabase_store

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
    print(f"DEBUG get_symptom_foods: symptom_ids = {symptom_ids}")

    if not symptom_ids:
        print("DEBUG get_symptom_foods: empty symptom_ids, returning empty")
        return [], []

    # List of possible junction table names (adjust to your schema)
    possible_tables = [
        "food_symptom_links",
        "food_symptoms",
        "symptom_food_links",
        "food_linked_symptoms",
        "symptom_foods",  # primary table
    ]

    store = get_supabase_store()
    foods_dataset = get_orchestrator().get_dataset("foods") or []
    foods_map = {f.get("id"): f for f in foods_dataset if f.get("id")}
    print(f"DEBUG get_symptom_foods: foods_map has {len(foods_map)} foods")

    helping_foods = []
    worsening_foods = []

    # Try each possible junction table until we find one that works
    junction_table = None
    rows = []
    for table in possible_tables:
        try:
            # Attempt to query the table for the given symptom_ids
            response = (
                store.client.table(table)
                .select("food_id, relationship_type, reason, priority, notes, doc_text")
                .in_("symptom_id", symptom_ids)
                .execute()
            )
            print(f"DEBUG get_symptom_foods: table {table} response data length = {len(response.data) if response.data else 0}")
            if response.data:
                rows = response.data
                junction_table = table
                logger.info(f"Found symptom-food links in table: {table}")
                break
        except Exception as e:
            print(f"DEBUG get_symptom_foods: table {table} query failed: {e}")
            continue

    if not junction_table:
        print(f"DEBUG get_symptom_foods: no junction table found, tried {possible_tables}")
        logger.warning(f"No junction table found for symptom-food links. Tried: {possible_tables}")
        return [], []

    print(f"DEBUG get_symptom_foods: retrieved {len(rows)} rows from {junction_table}")

    for link in rows:
        food_id = link.get("food_id")
        if not food_id:
            print("DEBUG get_symptom_foods: link missing food_id, skipping")
            continue
        food = foods_map.get(food_id)
        if not food:
            print(f"DEBUG get_symptom_foods: food_id {food_id} not found in foods_map")
            continue
        if food.get("status") != "published":
            print(f"DEBUG get_symptom_foods: food {food_id} status not published")
            continue

        food_copy = dict(food)
        food_copy["_link_data"] = {
            "reason": _clean_text(link.get("reason")),
            "priority": _normalize_priority(link.get("priority"), 5),
            "notes": _clean_text(link.get("notes")),
            "doc_text": _clean_text(link.get("doc_text")),
        }

        rel_type = _clean_text(link.get("relationship_type")).lower()
        print(f"DEBUG get_symptom_foods: link for food {food_id}, relationship_type = {rel_type}")

        # Use 'helps' for include, 'worsens' for avoid
        if rel_type == "helps":
            if food_copy["id"] not in [f["id"] for f in helping_foods]:
                helping_foods.append(food_copy)
                print(f"DEBUG get_symptom_foods: added {food_id} to helping_foods")
        elif rel_type == "worsens":
            if food_copy["id"] not in [f["id"] for f in worsening_foods]:
                worsening_foods.append(food_copy)
                print(f"DEBUG get_symptom_foods: added {food_id} to worsening_foods")
        else:
            print(f"DEBUG get_symptom_foods: unknown relationship_type {rel_type}, skipping")

    helping_foods.sort(key=lambda x: _normalize_priority(x.get("_link_data", {}).get("priority"), 5))
    worsening_foods.sort(key=lambda x: _normalize_priority(x.get("_link_data", {}).get("priority"), 5))

    print(f"DEBUG get_symptom_foods: final helping_foods count = {len(helping_foods)}, worsening_foods count = {len(worsening_foods)}")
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