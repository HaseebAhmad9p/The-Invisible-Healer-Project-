from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


DatasetRow = dict[str, Any]
RowNormalizer = Callable[[DatasetRow], DatasetRow]
RowSortKey = Callable[[DatasetRow], Any]


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _safe_lower(value: object) -> str:
    return _clean_text(value).lower()


def _text_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        items = value
    elif isinstance(value, (tuple, set)):
        items = list(value)
    else:
        items = [value]
    return [text for item in items if (text := _clean_text(item))]


def _dict_list(value: object) -> list[dict[str, Any]]:
    if isinstance(value, list):
        items = value
    elif isinstance(value, tuple):
        items = list(value)
    else:
        return []
    return [dict(item) for item in items if isinstance(item, dict)]


def _dict_or_empty(value: object) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _coerce_int(value: object, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _coerce_float(value: object, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _coerce_bool(value: object, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
    return bool(value)


def _base_row(row: object) -> DatasetRow:
    return dict(row) if isinstance(row, dict) else {}


def _normalize_categories(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["status"] = _clean_text(item.get("status")) or "active"
    return item


def _normalize_symptoms(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["patient_phrases"] = _text_list(item.get("patient_phrases"))
    item["synonyms"] = _text_list(item.get("synonyms"))
    item["linked_products"] = _dict_list(item.get("linked_products"))
    item["linked_remedies"] = _dict_list(item.get("linked_remedies"))
    return item


def _normalize_health_issues(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["aliases"] = _text_list(item.get("aliases"))
    item["red_flag_ids"] = _text_list(item.get("red_flag_ids"))
    item["baseline_product_ids"] = _text_list(item.get("baseline_product_ids"))
    item["baseline_remedy_ids"] = _text_list(item.get("baseline_remedy_ids"))
    item["baseline_product_docs"] = _dict_list(item.get("baseline_product_docs"))
    item["baseline_remedy_docs"] = _dict_list(item.get("baseline_remedy_docs"))
    item["questions"] = _dict_list(item.get("questions"))
    item["status"] = _clean_text(item.get("status")) or "draft"
    return item


def _normalize_products(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["formulation"] = _dict_list(item.get("formulation"))
    item["warnings"] = _text_list(item.get("warnings"))
    item["image_urls"] = _text_list(item.get("image_urls"))
    item["flags"] = _dict_or_empty(item.get("flags"))
    item["linked_symptoms"] = _dict_list(item.get("linked_symptoms"))
    return item


def _normalize_remedies(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["warnings"] = _text_list(item.get("warnings"))
    item["linked_symptoms"] = _dict_list(item.get("linked_symptoms"))
    return item


def _normalize_red_flags(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["triggers"] = _dict_list(item.get("triggers"))
    item["linked_symptoms"] = _dict_list(item.get("linked_symptoms"))
    return item


def _normalize_disease_symptoms(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["weight"] = _coerce_float(item.get("weight"), 0.0)
    item["is_hallmark"] = _coerce_bool(item.get("is_hallmark"), False)
    item.pop("questions", None)
    item["doc_ingredient_chunks"] = _dict_list(item.get("doc_ingredient_chunks"))
    item["doc_remedy_chunks"] = _dict_list(item.get("doc_remedy_chunks"))
    return item


def _normalize_food_categories(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["display_order"] = _coerce_int(item.get("display_order"), 0)
    item["status"] = _clean_text(item.get("status")) or "active"
    return item


def _normalize_foods(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["benefits"] = _text_list(item.get("benefits"))
    item["risks"] = _text_list(item.get("risks"))
    item["nutritional_context"] = _dict_or_empty(item.get("nutritional_context"))
    item["tags"] = _text_list(item.get("tags"))
    item["aliases"] = _text_list(item.get("aliases"))
    item["status"] = _clean_text(item.get("status")) or "draft"
    return item


def _normalize_health_issue_foods(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["priority"] = _coerce_int(item.get("priority"), 5)
    item["relationship_type"] = _clean_text(item.get("relationship_type")) or "include"
    return item


def _normalize_food_symptoms(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["priority"] = _coerce_int(item.get("priority"), 5)
    item["relationship_type"] = _clean_text(item.get("relationship_type")) or "helps"
    return item


def _normalize_blog_posts(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["health_issue_ids"] = _text_list(item.get("health_issue_ids"))
    item["symptom_ids"] = _text_list(item.get("symptom_ids"))
    item["food_ids"] = _text_list(item.get("food_ids"))
    item["product_ids"] = _text_list(item.get("product_ids"))
    item["remedy_ids"] = _text_list(item.get("remedy_ids"))
    item["tags"] = _text_list(item.get("tags"))
    item["sources"] = _dict_list(item.get("sources"))
    item["content_md"] = item.get("content_md") or ""
    item["status"] = _clean_text(item.get("status")) or "draft"
    item["visibility"] = _clean_text(item.get("visibility")) or "public"
    return item


def _normalize_videos(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["health_issue_ids"] = _text_list(item.get("health_issue_ids"))
    item["symptom_ids"] = _text_list(item.get("symptom_ids"))
    item["tags"] = _text_list(item.get("tags"))
    item["sources"] = _dict_list(item.get("sources"))
    item["status"] = _clean_text(item.get("status")) or "draft"
    return item


def _normalize_doctors(row: DatasetRow) -> DatasetRow:
    item = _base_row(row)
    item["specialty_category_ids"] = _text_list(item.get("specialty_category_ids"))
    item["health_issue_ids"] = _text_list(item.get("health_issue_ids"))
    item["languages"] = _text_list(item.get("languages"))
    item["consultation_modes"] = _text_list(item.get("consultation_modes"))
    item["status"] = _clean_text(item.get("status")) or "active"
    item["is_featured"] = _coerce_bool(item.get("is_featured"), False)
    item["sort_order"] = _coerce_int(item.get("sort_order"), 0)
    return item


def _name_sort_key(row: DatasetRow) -> tuple[str, str]:
    label = (
        _clean_text(row.get("name"))
        or _clean_text(row.get("title"))
        or _clean_text(row.get("display_name"))
        or _clean_text(row.get("full_name"))
        or _clean_text(row.get("id"))
    )
    return label.lower(), _safe_lower(row.get("id"))


def _food_category_sort_key(row: DatasetRow) -> tuple[int, str, str]:
    return (
        _coerce_int(row.get("display_order"), 0),
        _safe_lower(row.get("name")),
        _safe_lower(row.get("id")),
    )


def _disease_symptom_sort_key(row: DatasetRow) -> tuple[str, int, float, str]:
    return (
        _safe_lower(row.get("disease_id")),
        0 if _coerce_bool(row.get("is_hallmark"), False) else 1,
        -_coerce_float(row.get("weight"), 0.0),
        _safe_lower(row.get("symptom_id")),
    )


def _food_symptom_sort_key(row: DatasetRow) -> tuple[str, str, int, str]:
    return (
        _safe_lower(row.get("symptom_id")),
        _safe_lower(row.get("relationship_type")),
        _coerce_int(row.get("priority"), 5),
        _safe_lower(row.get("food_id")),
    )


def _health_issue_food_sort_key(row: DatasetRow) -> tuple[str, str, int, str]:
    return (
        _safe_lower(row.get("health_issue_id")),
        _safe_lower(row.get("relationship_type")),
        _coerce_int(row.get("priority"), 5),
        _safe_lower(row.get("food_id")),
    )


def _doctor_sort_key(row: DatasetRow) -> tuple[int, int, int, str, str]:
    return (
        0 if _clean_text(row.get("status")).lower() == "active" else 1,
        0 if _coerce_bool(row.get("is_featured"), False) else 1,
        _coerce_int(row.get("sort_order"), 0),
        (_clean_text(row.get("display_name")) or _clean_text(row.get("full_name")) or "doctor").lower(),
        _safe_lower(row.get("id")),
    )


@dataclass(frozen=True)
class DatasetDefinition:
    name: str
    table: str
    id_field: str = "id"
    normalizer: RowNormalizer = _base_row
    sort_key: RowSortKey | None = None

    def normalize_rows(self, rows: list[DatasetRow]) -> list[DatasetRow]:
        normalized = [self.normalizer(row) for row in rows if isinstance(row, dict)]
        if self.sort_key is not None:
            normalized.sort(key=self.sort_key)
        return normalized


DATASET_DEFINITIONS = [
    DatasetDefinition(name="health_issues", table="health_issues", normalizer=_normalize_health_issues, sort_key=_name_sort_key),
    DatasetDefinition(name="symptoms", table="symptoms", normalizer=_normalize_symptoms, sort_key=_name_sort_key),
    DatasetDefinition(name="remedies", table="remedies", normalizer=_normalize_remedies, sort_key=_name_sort_key),
    DatasetDefinition(name="products", table="products", normalizer=_normalize_products, sort_key=_name_sort_key),
    DatasetDefinition(name="categories", table="categories", normalizer=_normalize_categories, sort_key=_name_sort_key),
    DatasetDefinition(name="red_flags", table="red_flags", normalizer=_normalize_red_flags, sort_key=_name_sort_key),
    DatasetDefinition(name="foods", table="foods", normalizer=_normalize_foods, sort_key=_name_sort_key),
    DatasetDefinition(name="food_categories", table="food_categories", normalizer=_normalize_food_categories, sort_key=_food_category_sort_key),
    DatasetDefinition(name="disease_symptoms", table="disease_symptoms", normalizer=_normalize_disease_symptoms, sort_key=_disease_symptom_sort_key),
    DatasetDefinition(name="food_symptoms", table="food_symptoms", normalizer=_normalize_food_symptoms, sort_key=_food_symptom_sort_key),
    DatasetDefinition(name="health_issue_foods", table="health_issue_foods", normalizer=_normalize_health_issue_foods, sort_key=_health_issue_food_sort_key),
    DatasetDefinition(name="blog_posts", table="blog_posts", normalizer=_normalize_blog_posts, sort_key=_name_sort_key),
    DatasetDefinition(name="videos", table="videos", normalizer=_normalize_videos, sort_key=_name_sort_key),
    DatasetDefinition(name="doctors", table="doctors", normalizer=_normalize_doctors, sort_key=_doctor_sort_key),
]

DATASET_REGISTRY = {definition.name: definition for definition in DATASET_DEFINITIONS}
