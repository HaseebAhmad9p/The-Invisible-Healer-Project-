"""
Shared dataset access helpers for recommendation builders and follow-up context.
"""

from ....orchestrator import get_orchestrator


def get_dataset(table: str) -> list[dict]:
    """Return a dataset as a list, falling back to an empty list."""
    dataset = get_orchestrator().get_dataset(table) or []
    return dataset if isinstance(dataset, list) else []


def fetch_by_ids(table: str, ids: list[str]) -> list[dict]:
    """Return dataset rows whose ``id`` is present in ``ids``."""
    if not ids:
        return []
    wanted = set(ids)
    return [item for item in get_dataset(table) if item.get("id") in wanted]
