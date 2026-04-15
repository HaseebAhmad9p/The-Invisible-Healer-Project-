from __future__ import annotations

from typing import Protocol
from fastapi import HTTPException, status

from ...schemas.admin.health_issues import DiseaseSymptomLink, DiseaseSymptomLinkInput, HealthIssuePayload
from ...schemas.admin.products import ProductPayload
from ...schemas.admin.remedies import RemedyPayload
from ...schemas.admin.symptoms import SymptomPayload


class StoreProtocol(Protocol):
    """Protocol for store implementations."""
    def list_entities(self, entity_type: str) -> list[dict]: ...
    def list_entity_ids(self, entity_type: str) -> set[str]: ...
    def read_links(self, filename: str) -> list[dict]: ...
    def write_links(self, filename: str, payload: list[dict]) -> None: ...
    def read_entity(self, entity_type: str, entity_id: str) -> dict | None: ...
    def update_entity(self, entity_type: str, entity_id: str, payload: dict) -> None: ...
    def create_entity(self, entity_type: str, entity_id: str, payload: dict) -> None: ...


def _missing_ids(ids: list[str], valid_ids: set[str]) -> list[str]:
    return sorted({item for item in ids if item not in valid_ids})


def _raise_bad_request(message: str, missing_ids: list[str] | None = None) -> None:
    detail: dict[str, object] = {"message": message}
    if missing_ids:
        detail["missing_ids"] = missing_ids
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def _raise_conflict(message: str, references: list[str] | None = None) -> None:
    detail: dict[str, object] = {"message": message}
    if references:
        detail["referenced_by"] = references
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def _remove_id(items: list[str], target: str) -> list[str]:
    return [item for item in items if item != target]


def _remove_objects(items: list[dict], key: str, target: str) -> list[dict]:
    cleaned: list[dict] = []
    for item in items:
        if isinstance(item, dict):
            if item.get(key) != target:
                cleaned.append(item)
        else:
            if item != target:
                cleaned.append(item)
    return cleaned


def _ensure_fallback_category(store: StoreProtocol, exclude_id: str) -> tuple[str, bool]:
    existing_ids = store.list_entity_ids("categories")
    if "cat_general" in existing_ids and "cat_general" != exclude_id:
        return "cat_general", False
    if "cat_uncategorized" in existing_ids and "cat_uncategorized" != exclude_id:
        return "cat_uncategorized", False

    base = "cat_uncategorized"
    candidate = base
    counter = 2
    while candidate in existing_ids or candidate == exclude_id:
        candidate = f"{base}_{counter}"
        counter += 1

    payload = {
        "name": "Uncategorized",
        "description": "Auto-created fallback category (created on delete cleanup).",
        "status": "active",
    }
    store.create_entity("categories", candidate, payload)
    return candidate, True


# =============================================================================
# CASCADE DELETE PROTECTION
# =============================================================================

def check_category_references(category_id: str, store: StoreProtocol) -> None:
    """Check if a category is referenced by any other entities.

    Raises HTTP 409 Conflict if the category is in use.
    """
    references = []

    # Check symptoms
    for item in store.list_entities("symptoms"):
        if item.get("category_id") == category_id:
            references.append(f"symptom:{item.get('id')}")

    # Check red_flags
    for item in store.list_entities("red_flags"):
        if item.get("category_id") == category_id:
            references.append(f"red_flag:{item.get('id')}")

    # Check remedies
    for item in store.list_entities("remedies"):
        if item.get("category_id") == category_id:
            references.append(f"remedy:{item.get('id')}")

    # Check products
    for item in store.list_entities("products"):
        if item.get("category_id") == category_id:
            references.append(f"product:{item.get('id')}")

    # Check health_issues
    for item in store.list_entities("health_issues"):
        if item.get("category_id") == category_id:
            references.append(f"health_issue:{item.get('id')}")

    if references:
        _raise_conflict(
            f"Cannot delete category '{category_id}': it is referenced by {len(references)} entities",
            references[:10],  # Limit to first 10 to avoid huge error messages
        )


def check_symptom_references(symptom_id: str, store: StoreProtocol) -> None:
    """Check if a symptom is referenced by health issues or other entities.

    Raises HTTP 409 Conflict if the symptom is in use.
    """
    references = []

    # Check disease_symptoms links
    disease_symptom_links = store.read_links("disease_symptoms.json")
    for link in disease_symptom_links:
        if link.get("symptom_id") == symptom_id:
            references.append(f"health_issue:{link.get('disease_id')}")

    # Check red_flags with linked_symptoms
    for item in store.list_entities("red_flags"):
        linked_symptoms = item.get("linked_symptoms", [])
        for link in linked_symptoms:
            if link.get("symptom_id") == symptom_id:
                references.append(f"red_flag:{item.get('id')}")
                break

    if references:
        _raise_conflict(
            f"Cannot delete symptom '{symptom_id}': it is referenced by {len(references)} entities",
            references[:10],
        )


def check_red_flag_references(red_flag_id: str, store: StoreProtocol) -> None:
    """Check if a red flag is referenced by health issues.

    Raises HTTP 409 Conflict if the red flag is in use.
    """
    references = []

    # Check health issues baseline red flags
    for item in store.list_entities("health_issues"):
        if red_flag_id in item.get("red_flag_ids", []):
            references.append(f"health_issue:{item.get('id')}")

    if references:
        _raise_conflict(
            f"Cannot delete red flag '{red_flag_id}': it is referenced by {len(references)} entities",
            references[:10],
        )


def check_remedy_references(remedy_id: str, store: StoreProtocol) -> None:
    """Check if a remedy is referenced by health issues.

    Raises HTTP 409 Conflict if the remedy is in use.
    """
    references = []

    # Check health issues baseline remedies
    for item in store.list_entities("health_issues"):
        if remedy_id in item.get("baseline_remedy_ids", []):
            references.append(f"health_issue:{item.get('id')}")

    # Check symptoms linked remedies
    for item in store.list_entities("symptoms"):
        linked = item.get("linked_remedies", []) or []
        for link in linked:
            if link.get("remedy_id") == remedy_id:
                references.append(f"symptom:{item.get('id')}")
                break

    if references:
        _raise_conflict(
            f"Cannot delete remedy '{remedy_id}': it is referenced by {len(references)} entities",
            references[:10],
        )


def check_product_references(product_id: str, store: StoreProtocol) -> None:
    """Check if a product is referenced by health issues.

    Raises HTTP 409 Conflict if the product is in use.
    """
    references = []

    # Check health issues baseline products
    for item in store.list_entities("health_issues"):
        if product_id in item.get("baseline_product_ids", []):
            references.append(f"health_issue:{item.get('id')}")

    # Check symptoms linked products
    for item in store.list_entities("symptoms"):
        linked = item.get("linked_products", []) or []
        for link in linked:
            if link.get("product_id") == product_id:
                references.append(f"symptom:{item.get('id')}")
                break

    if references:
        _raise_conflict(
            f"Cannot delete product '{product_id}': it is referenced by {len(references)} entities",
            references[:10],
        )


def cleanup_category_references(category_id: str, store: StoreProtocol) -> tuple[list[str], list[str]]:
    """Remove references to a category and return (references, notes)."""
    references: list[str] = []
    notes: list[str] = []

    # Clear parent category references
    for item in store.list_entities("categories"):
        if item.get("parent_category_id") == category_id:
            store.update_entity("categories", item.get("id"), {"parent_category_id": None})
            references.append(f"category:{item.get('id')}")

    # Reassign required category_id fields to a fallback category
    required_entities = ["symptoms", "products", "remedies", "red_flags", "health_issues"]
    required_refs: list[tuple[str, str]] = []
    for entity_type in required_entities:
        for item in store.list_entities(entity_type):
            if item.get("category_id") == category_id:
                required_refs.append((entity_type, item.get("id")))

    if required_refs:
        fallback_id, created = _ensure_fallback_category(store, exclude_id=category_id)
        for entity_type, item_id in required_refs:
            store.update_entity(entity_type, item_id, {"category_id": fallback_id})
            references.append(f"{entity_type}:{item_id}")
        note = f"Reassigned {len(required_refs)} item(s) to {fallback_id}."
        if created:
            note = f"{note} (Created fallback category)"
        notes.append(note)

    # Optional category_id fields
    for entity_type in ["videos", "blog_posts", "consultation_requests"]:
        for item in store.list_entities(entity_type):
            if item.get("category_id") == category_id:
                store.update_entity(entity_type, item.get("id"), {"category_id": None})
                references.append(f"{entity_type}:{item.get('id')}")

    # Doctors: remove from specialty_category_ids
    for item in store.list_entities("doctors"):
        specialties = item.get("specialty_category_ids") or []
        if category_id in specialties:
            store.update_entity(
                "doctors",
                item.get("id"),
                {"specialty_category_ids": _remove_id(specialties, category_id)},
            )
            references.append(f"doctor:{item.get('id')}")

    return references, notes


def cleanup_food_category_references(food_category_id: str, store: StoreProtocol) -> list[str]:
    references: list[str] = []
    for item in store.list_entities("foods"):
        if item.get("category_id") == food_category_id:
            store.update_entity("foods", item.get("id"), {"category_id": None})
            references.append(f"food:{item.get('id')}")
    return references


def cleanup_symptom_references(symptom_id: str, store: StoreProtocol) -> list[str]:
    references: list[str] = []

    # disease_symptoms links
    links = store.read_links("disease_symptoms.json")
    removed_links = [link for link in links if link.get("symptom_id") == symptom_id]
    if removed_links:
        remaining = [link for link in links if link.get("symptom_id") != symptom_id]
        store.write_links("disease_symptoms.json", remaining)
        for link in removed_links:
            references.append(f"health_issue:{link.get('disease_id')}")

    # food_symptoms links
    links = store.read_links("food_symptoms.json")
    removed_links = [link for link in links if link.get("symptom_id") == symptom_id]
    if removed_links:
        remaining = [link for link in links if link.get("symptom_id") != symptom_id]
        store.write_links("food_symptoms.json", remaining)
        for link in removed_links:
            references.append(f"food:{link.get('food_id')}")

    # red flags linked_symptoms
    for item in store.list_entities("red_flags"):
        linked = item.get("linked_symptoms") or []
        updated = _remove_objects(linked, "symptom_id", symptom_id)
        if len(updated) != len(linked):
            store.update_entity("red_flags", item.get("id"), {"linked_symptoms": updated})
            references.append(f"red_flag:{item.get('id')}")

    # legacy product/remedy linked_symptoms (if present)
    for item in store.list_entities("products"):
        linked = item.get("linked_symptoms") or []
        updated = _remove_objects(linked, "symptom_id", symptom_id)
        if len(updated) != len(linked):
            store.update_entity("products", item.get("id"), {"linked_symptoms": updated})
            references.append(f"product:{item.get('id')}")

    for item in store.list_entities("remedies"):
        linked = item.get("linked_symptoms") or []
        updated = _remove_objects(linked, "symptom_id", symptom_id)
        if len(updated) != len(linked):
            store.update_entity("remedies", item.get("id"), {"linked_symptoms": updated})
            references.append(f"remedy:{item.get('id')}")

    # blog posts
    for item in store.list_entities("blog_posts"):
        symptom_ids = item.get("symptom_ids") or []
        if symptom_id in symptom_ids:
            store.update_entity("blog_posts", item.get("id"), {"symptom_ids": _remove_id(symptom_ids, symptom_id)})
            references.append(f"blog_post:{item.get('id')}")

    # videos
    for item in store.list_entities("videos"):
        symptom_ids = item.get("symptom_ids") or []
        if symptom_id in symptom_ids:
            store.update_entity("videos", item.get("id"), {"symptom_ids": _remove_id(symptom_ids, symptom_id)})
            references.append(f"video:{item.get('id')}")

    # consultation requests
    for item in store.list_entities("consultation_requests"):
        symptom_ids = item.get("symptom_ids") or []
        if symptom_id in symptom_ids:
            store.update_entity(
                "consultation_requests",
                item.get("id"),
                {"symptom_ids": _remove_id(symptom_ids, symptom_id)},
            )
            references.append(f"consultation_request:{item.get('id')}")

    return references


def cleanup_product_references(product_id: str, store: StoreProtocol) -> list[str]:
    references: list[str] = []

    # Health issues baseline products + docs
    for item in store.list_entities("health_issues"):
        baseline_ids = item.get("baseline_product_ids") or []
        docs = item.get("baseline_product_docs") or []
        updated_ids = _remove_id(baseline_ids, product_id)
        updated_docs = _remove_objects(docs, "product_id", product_id)
        if updated_ids != baseline_ids or updated_docs != docs:
            store.update_entity(
                "health_issues",
                item.get("id"),
                {"baseline_product_ids": updated_ids, "baseline_product_docs": updated_docs},
            )
            references.append(f"health_issue:{item.get('id')}")

    # Symptoms linked products
    for item in store.list_entities("symptoms"):
        linked = item.get("linked_products") or []
        updated = _remove_objects(linked, "product_id", product_id)
        if len(updated) != len(linked):
            store.update_entity("symptoms", item.get("id"), {"linked_products": updated})
            references.append(f"symptom:{item.get('id')}")

    # disease_symptoms doc_ingredient_chunks
    links = store.read_links("disease_symptoms.json")
    updated_links = []
    changed = False
    for link in links:
        chunks = link.get("doc_ingredient_chunks") or []
        updated_chunks = _remove_objects(chunks, "product_id", product_id)
        if updated_chunks != chunks:
            changed = True
            link = dict(link)
            link["doc_ingredient_chunks"] = updated_chunks
            references.append(f"disease_symptoms:{link.get('disease_id')}:{link.get('symptom_id')}")
        updated_links.append(link)
    if changed:
        store.write_links("disease_symptoms.json", updated_links)

    # blog posts
    for item in store.list_entities("blog_posts"):
        product_ids = item.get("product_ids") or []
        if product_id in product_ids:
            store.update_entity("blog_posts", item.get("id"), {"product_ids": _remove_id(product_ids, product_id)})
            references.append(f"blog_post:{item.get('id')}")

    return references


def cleanup_remedy_references(remedy_id: str, store: StoreProtocol) -> list[str]:
    references: list[str] = []

    # Health issues baseline remedies + docs
    for item in store.list_entities("health_issues"):
        baseline_ids = item.get("baseline_remedy_ids") or []
        docs = item.get("baseline_remedy_docs") or []
        updated_ids = _remove_id(baseline_ids, remedy_id)
        updated_docs = _remove_objects(docs, "remedy_id", remedy_id)
        if updated_ids != baseline_ids or updated_docs != docs:
            store.update_entity(
                "health_issues",
                item.get("id"),
                {"baseline_remedy_ids": updated_ids, "baseline_remedy_docs": updated_docs},
            )
            references.append(f"health_issue:{item.get('id')}")

    # Symptoms linked remedies
    for item in store.list_entities("symptoms"):
        linked = item.get("linked_remedies") or []
        updated = _remove_objects(linked, "remedy_id", remedy_id)
        if len(updated) != len(linked):
            store.update_entity("symptoms", item.get("id"), {"linked_remedies": updated})
            references.append(f"symptom:{item.get('id')}")

    # blog posts
    for item in store.list_entities("blog_posts"):
        remedy_ids = item.get("remedy_ids") or []
        if remedy_id in remedy_ids:
            store.update_entity("blog_posts", item.get("id"), {"remedy_ids": _remove_id(remedy_ids, remedy_id)})
            references.append(f"blog_post:{item.get('id')}")

    return references


def cleanup_red_flag_references(red_flag_id: str, store: StoreProtocol) -> list[str]:
    references: list[str] = []
    for item in store.list_entities("health_issues"):
        red_flag_ids = item.get("red_flag_ids") or []
        if red_flag_id in red_flag_ids:
            store.update_entity(
                "health_issues",
                item.get("id"),
                {"red_flag_ids": _remove_id(red_flag_ids, red_flag_id)},
            )
            references.append(f"health_issue:{item.get('id')}")
    return references


def cleanup_food_references(food_id: str, store: StoreProtocol) -> list[str]:
    references: list[str] = []

    # health_issue_foods links
    links = store.read_links("health_issue_foods.json")
    removed_links = [link for link in links if link.get("food_id") == food_id]
    if removed_links:
        remaining = [link for link in links if link.get("food_id") != food_id]
        store.write_links("health_issue_foods.json", remaining)
        for link in removed_links:
            references.append(f"health_issue:{link.get('health_issue_id')}")

    # food_symptoms links
    links = store.read_links("food_symptoms.json")
    removed_links = [link for link in links if link.get("food_id") == food_id]
    if removed_links:
        remaining = [link for link in links if link.get("food_id") != food_id]
        store.write_links("food_symptoms.json", remaining)
        for link in removed_links:
            references.append(f"symptom:{link.get('symptom_id')}")

    # blog posts
    for item in store.list_entities("blog_posts"):
        food_ids = item.get("food_ids") or []
        if food_id in food_ids:
            store.update_entity("blog_posts", item.get("id"), {"food_ids": _remove_id(food_ids, food_id)})
            references.append(f"blog_post:{item.get('id')}")

    return references


def cleanup_health_issue_references(health_issue_id: str, store: StoreProtocol) -> list[str]:
    references: list[str] = []

    # disease_symptoms links
    links = store.read_links("disease_symptoms.json")
    removed_links = [link for link in links if link.get("disease_id") == health_issue_id]
    if removed_links:
        remaining = [link for link in links if link.get("disease_id") != health_issue_id]
        store.write_links("disease_symptoms.json", remaining)
        for link in removed_links:
            references.append(f"symptom:{link.get('symptom_id')}")

    # health_issue_foods links
    links = store.read_links("health_issue_foods.json")
    removed_links = [link for link in links if link.get("health_issue_id") == health_issue_id]
    if removed_links:
        remaining = [link for link in links if link.get("health_issue_id") != health_issue_id]
        store.write_links("health_issue_foods.json", remaining)
        for link in removed_links:
            references.append(f"food:{link.get('food_id')}")

    # blog posts
    for item in store.list_entities("blog_posts"):
        issue_ids = item.get("health_issue_ids") or []
        if health_issue_id in issue_ids:
            store.update_entity(
                "blog_posts",
                item.get("id"),
                {"health_issue_ids": _remove_id(issue_ids, health_issue_id)},
            )
            references.append(f"blog_post:{item.get('id')}")

    # videos
    for item in store.list_entities("videos"):
        issue_ids = item.get("health_issue_ids") or []
        if health_issue_id in issue_ids:
            store.update_entity(
                "videos",
                item.get("id"),
                {"health_issue_ids": _remove_id(issue_ids, health_issue_id)},
            )
            references.append(f"video:{item.get('id')}")

    # doctors
    for item in store.list_entities("doctors"):
        issue_ids = item.get("health_issue_ids") or []
        if health_issue_id in issue_ids:
            store.update_entity(
                "doctors",
                item.get("id"),
                {"health_issue_ids": _remove_id(issue_ids, health_issue_id)},
            )
            references.append(f"doctor:{item.get('id')}")

    # consultation requests
    for item in store.list_entities("consultation_requests"):
        if item.get("health_issue_id") == health_issue_id:
            store.update_entity("consultation_requests", item.get("id"), {"health_issue_id": None})
            references.append(f"consultation_request:{item.get('id')}")

    return references


# =============================================================================
# VALIDATION HELPERS
# =============================================================================


def _category_map(store: StoreProtocol, entity_type: str) -> dict[str, str]:
    items = store.list_entities(entity_type)
    mapping: dict[str, str] = {}
    for item in items:
        entity_id = item.get("id")
        category_id = item.get("category_id")
        if entity_id and category_id:
            mapping[entity_id] = category_id
    return mapping


def validate_symptom_references(payload: SymptomPayload, store: StoreProtocol) -> None:
    if not payload.name.strip():
        _raise_bad_request("Symptom name is required")
    if not payload.overview.strip():
        _raise_bad_request("Symptom overview is required")
    if not payload.category_id.strip():
        _raise_bad_request("category_id is required")

    category_ids = store.list_entity_ids("categories")
    if payload.category_id not in category_ids:
        _raise_bad_request("Unknown category_id", [payload.category_id])

    # Validate linked products
    product_ids = store.list_entity_ids("products")
    linked_product_ids = [link.product_id for link in payload.linked_products if link.product_id]
    missing_products = _missing_ids(linked_product_ids, product_ids)
    if missing_products:
        _raise_bad_request("Unknown product_id in linked_products", missing_products)
    if any(not link.product_id for link in payload.linked_products):
        _raise_bad_request("linked_products requires product_id")
    if len(set(linked_product_ids)) != len(linked_product_ids):
        _raise_bad_request("Duplicate product_id in linked_products")

    # Validate linked remedies
    remedy_ids = store.list_entity_ids("remedies")
    linked_remedy_ids = [link.remedy_id for link in payload.linked_remedies if link.remedy_id]
    missing_remedies = _missing_ids(linked_remedy_ids, remedy_ids)
    if missing_remedies:
        _raise_bad_request("Unknown remedy_id in linked_remedies", missing_remedies)
    if any(not link.remedy_id for link in payload.linked_remedies):
        _raise_bad_request("linked_remedies requires remedy_id")
    if len(set(linked_remedy_ids)) != len(linked_remedy_ids):
        _raise_bad_request("Duplicate remedy_id in linked_remedies")


def validate_remedy_references(payload: RemedyPayload, store: StoreProtocol) -> None:
    if not payload.name.strip():
        _raise_bad_request("Remedy name is required")
    if not payload.category_id.strip():
        _raise_bad_request("category_id is required")
    if not payload.instructions.strip():
        _raise_bad_request("Instructions are required")

    allowed_action_types = {
        "oral",
        "topical",
        "rest",
        "hydration",
        "diet",
        "exercise",
        "monitoring",
        "breathing",
        "other",
    }
    if payload.action_type not in allowed_action_types:
        _raise_bad_request("action_type must be a valid value")

    category_ids = store.list_entity_ids("categories")
    if payload.category_id not in category_ids:
        _raise_bad_request(f"category_id does not exist: {payload.category_id}")


def validate_product_references(payload: ProductPayload, store: StoreProtocol) -> None:
    if not payload.name.strip():
        _raise_bad_request("Product name is required")
    if not payload.category_id.strip():
        _raise_bad_request("category_id is required")

    category_ids = store.list_entity_ids("categories")
    if payload.category_id not in category_ids:
        _raise_bad_request(f"category_id does not exist: {payload.category_id}")

    for item in payload.formulation:
        if not item.ingredient.strip() or not item.amount.strip():
            _raise_bad_request("Formulation items require ingredient and amount")


def _validate_baseline_category(
    entity_type: str,
    entity_ids: list[str],
    allowed_categories: set[str],
    store: StoreProtocol,
) -> None:
    """Validate that baseline entities are from allowed categories.

    Allowed categories are: the health issue's category OR 'cat_general'.
    """
    category_map = _category_map(store, entity_type)
    invalid_ids = []
    for entity_id in entity_ids:
        entity_category = category_map.get(entity_id)
        if entity_category and entity_category not in allowed_categories:
            invalid_ids.append(entity_id)
    if invalid_ids:
        _raise_bad_request(
            f"Baseline {entity_type} must be from the same category or 'cat_general'",
            invalid_ids,
        )


def _validate_question_decision(
    decision: object,
    product_ids: set[str],
    question_ids: set[str],
    context: str,
) -> None:
    if not decision:
        return

    next_question_id = getattr(decision, "next_question_id", None)
    stop_questions = getattr(decision, "stop_questions", None)
    if next_question_id:
        if next_question_id not in question_ids:
            _raise_bad_request(f"Unknown next_question_id in {context}", [next_question_id])
        if stop_questions is True:
            _raise_bad_request(
                f"{context} cannot both stop remaining questions and jump to another question",
                [next_question_id],
            )

    products = getattr(decision, "products", None) or []
    missing_products = [
        product.product_id
        for product in products
        if getattr(product, "product_id", None) not in product_ids
    ]
    if missing_products:
        _raise_bad_request(f"Unknown product_id in {context}", missing_products)


def _validate_health_issue_questions(payload: HealthIssuePayload, product_ids: set[str]) -> None:
    question_ids: set[str] = set()
    duplicate_question_ids: set[str] = set()

    for question in payload.questions:
        if question.id in question_ids:
            duplicate_question_ids.add(question.id)
        question_ids.add(question.id)

    if duplicate_question_ids:
        _raise_bad_request("Duplicate health issue question id", sorted(duplicate_question_ids))

    for index, question in enumerate(payload.questions):
        context = f"health issue question {index + 1} ({question.id})"
        if not question.text.strip():
            _raise_bad_request(f"Question text is required in {context}")

        if question.type in {"single_choice", "multi_choice"} and len(question.options or []) < 2:
            _raise_bad_request(f"Choice questions require at least 2 options in {context}")

        if question.type == "yes_no":
            _validate_question_decision(question.on_yes, product_ids, question_ids, f"{context} YES branch")
            _validate_question_decision(question.on_no, product_ids, question_ids, f"{context} NO branch")
            continue

        for rule_index, rule in enumerate(question.answer_logic or []):
            rule_context = f"{context} answer logic rule {rule_index + 1}"
            if rule.operator == "between" and rule.value_to in {None, ""}:
                _raise_bad_request(f"Between rules require a second value in {rule_context}")
            _validate_question_decision(rule.decision, product_ids, question_ids, rule_context)


def validate_health_issue_references(payload: HealthIssuePayload, store: StoreProtocol) -> None:
    if not payload.name.strip():
        _raise_bad_request("Health issue name is required")
    if not payload.overview.strip():
        _raise_bad_request("Health issue overview is required")

    category_ids = store.list_entity_ids("categories")
    if payload.category_id not in category_ids:
        _raise_bad_request("Unknown category_id", [payload.category_id])

    # Validate red flags exist
    red_flag_ids = store.list_entity_ids("red_flags")
    missing_red_flags = _missing_ids(payload.red_flag_ids, red_flag_ids)
    if missing_red_flags:
        _raise_bad_request("Unknown red_flag_ids", missing_red_flags)

    # Validate products exist
    product_ids = store.list_entity_ids("products")
    missing_products = _missing_ids(payload.baseline_product_ids, product_ids)
    if missing_products:
        _raise_bad_request("Unknown baseline_product_ids", missing_products)

    _validate_health_issue_questions(payload, product_ids)

    # Validate remedies exist
    remedy_ids = store.list_entity_ids("remedies")
    missing_remedies = _missing_ids(payload.baseline_remedy_ids, remedy_ids)
    if missing_remedies:
        _raise_bad_request("Unknown baseline_remedy_ids", missing_remedies)

    # Validate foods (include/avoid) if provided
    food_ids = store.list_entity_ids("foods")
    missing_foods = _missing_ids(
        [link.food_id for link in payload.foods_to_include + payload.foods_to_avoid],
        food_ids,
    )
    if missing_foods:
        _raise_bad_request("Unknown food_id(s) in foods_to_include/foods_to_avoid", missing_foods)

    symptom_ids = store.list_entity_ids("symptoms")
    if not symptom_ids:
        _raise_bad_request("You must create Symptoms first before creating a Health Issue")

    if len(payload.related_symptoms) < 1:
        _raise_bad_request("Health issues require at least 1 related symptom")

    _validate_disease_symptom_links(
        payload.related_symptoms,
        symptom_ids,
        product_ids,
        remedy_ids,
    )


def _validate_disease_symptom_links(
    links: list[DiseaseSymptomLinkInput],
    symptom_ids: set[str],
    product_ids: set[str],
    remedy_ids: set[str],
) -> None:
    seen: set[str] = set()
    for link in links:
        if link.symptom_id not in symptom_ids:
            _raise_bad_request("Unknown symptom_id", [link.symptom_id])
        if link.symptom_id in seen:
            _raise_bad_request("Duplicate symptom link", [link.symptom_id])
        seen.add(link.symptom_id)

        invalid_products = [
            chunk.product_id
            for chunk in (link.doc_ingredient_chunks or [])
            if chunk.product_id not in product_ids
        ]
        if invalid_products:
            _raise_bad_request("Unknown product_id in doc_ingredient_chunks", invalid_products)

        invalid_remedies = [
            chunk.remedy_id
            for chunk in (link.doc_remedy_chunks or [])
            if chunk.remedy_id not in remedy_ids
        ]
        if invalid_remedies:
            _raise_bad_request("Unknown remedy_id in doc_remedy_chunks", invalid_remedies)


def validate_disease_symptom_links(links: list[DiseaseSymptomLink], store: StoreProtocol) -> None:
    disease_ids = store.list_entity_ids("health_issues")
    symptom_ids = store.list_entity_ids("symptoms")
    seen: set[tuple[str, str]] = set()

    for link in links:
        if link.disease_id not in disease_ids:
            _raise_bad_request("Unknown disease_id", [link.disease_id])
        if link.symptom_id not in symptom_ids:
            _raise_bad_request("Unknown symptom_id", [link.symptom_id])

        key = (link.disease_id, link.symptom_id)
        if key in seen:
            _raise_bad_request(
                "Duplicate disease/symptom link",
                [f"{link.disease_id}:{link.symptom_id}"],
            )
        seen.add(key)
