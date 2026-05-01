from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter

from ..base import (
    build_delete_result,
    parse_entity,
    parse_entity_list,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_health_issue_id, preserve_rich_content
from ...schemas.admin.common import DeleteResult, Metadata
from ...schemas.admin.foods import HealthIssueFoodLink, HealthIssueFoodLinkInput
from ...schemas.admin.health_issues import (
    DiseaseSymptomLink,
    DiseaseSymptomLinkInput,
    HealthIssue,
    HealthIssuePayload,
    HealthIssueSummary,
)
from ...services.storage.supabase_store import get_supabase_store
from ...services.validators.referential import (
    cleanup_health_issue_references,
    validate_health_issue_references,
)

router = APIRouter(prefix="/health-issues", tags=["admin-health-issues"])
logger = logging.getLogger(__name__)

store = get_supabase_store()

def _supports_health_issue_questions() -> bool:
    """Check if health_issues table has questions column"""
    try:
        store.client.table("health_issues").select("questions").limit(1).execute()
        return True
    except Exception as exc:
        logger.warning("health_issues.questions is unavailable: %s", exc)
        return False


def _ensure_questions_column_if_needed(payload: HealthIssuePayload) -> None:
    """Ensure database has required question columns before saving"""
    has_health_issue_questions = bool(payload.questions)

    if has_health_issue_questions and not _supports_health_issue_questions():
        raise_bad_request(
            "Health issue question storage is not ready in database. Apply migration "
            "to add 'questions' column to the 'health_issues' table first."
        )


def _parse_health_issue(raw: dict) -> HealthIssue:
    return parse_entity(HealthIssue, raw, "health issue")


def _parse_health_issue_summary(raw: dict) -> HealthIssueSummary:
    return parse_entity(HealthIssueSummary, raw, "health issue summary")


def _parse_links(raw: list[dict]) -> list[DiseaseSymptomLink]:
    return parse_entity_list(DiseaseSymptomLink, raw, "disease symptom link")


def _group_links_by(raw_links: list[dict], key: str) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for link in raw_links:
        parent_id = link.get(key)
        if parent_id:
            grouped.setdefault(str(parent_id), []).append(link)
    return grouped


def _links_for_disease(disease_id: str) -> list[DiseaseSymptomLink]:
    return _parse_links(store.get_links_for_disease(disease_id))


def _replace_disease_links(
    disease_id: str,
    related: list[DiseaseSymptomLinkInput],
) -> list[DiseaseSymptomLink]:
    next_links = [
        link.model_dump(mode="json")
        for link in related
    ]
    return _parse_links(store.replace_disease_links(disease_id, next_links))


def _parse_food_links(raw: list[dict]) -> list[HealthIssueFoodLink]:
    return parse_entity_list(HealthIssueFoodLink, raw, "health issue food link")


def _split_food_links(raw_links: list[dict]) -> tuple[list[HealthIssueFoodLink], list[HealthIssueFoodLink]]:
    include_links: list[HealthIssueFoodLink] = []
    avoid_links: list[HealthIssueFoodLink] = []

    for link in raw_links:
        parsed = HealthIssueFoodLink.model_validate(link)
        if parsed.relationship_type == "include":
            include_links.append(parsed)
        else:
            avoid_links.append(parsed)

    return include_links, avoid_links


def _food_links_for_health_issue(
    health_issue_id: str,
) -> tuple[list[HealthIssueFoodLink], list[HealthIssueFoodLink]]:
    """Get food links for a health issue, split into include and avoid lists."""
    return _split_food_links(store.get_foods_for_health_issue(health_issue_id))


def _replace_food_links(
    health_issue_id: str,
    foods_to_include: list[HealthIssueFoodLinkInput],
    foods_to_avoid: list[HealthIssueFoodLinkInput],
) -> tuple[list[HealthIssueFoodLink], list[HealthIssueFoodLink]]:
    """Replace all food links for a health issue."""
    # Create include links
    include_links = [
        {
            "relationship_type": "include",
            **link.model_dump(exclude={"relationship_type"}),
        }
        for link in foods_to_include
    ]

    # Create avoid links
    avoid_links = [
        {
            "relationship_type": "avoid",
            **link.model_dump(exclude={"relationship_type"}),
        }
        for link in foods_to_avoid
    ]

    return _split_food_links(
        store.replace_health_issue_food_links(health_issue_id, include_links + avoid_links)
    )


@router.get("", response_model=list[HealthIssue])
def list_health_issues() -> list[HealthIssue]:
    """List all health issues with their related symptoms and food links"""
    items = store.list_entities("health_issues")
    symptom_links_by_issue = _group_links_by(store.read_links("disease_symptoms.json"), "disease_id")
    food_links_by_issue = _group_links_by(store.read_links("health_issue_foods.json"), "health_issue_id")
    results: list[HealthIssue] = []

    for item in items:
        issue = _parse_health_issue(item)
        related = _parse_links(symptom_links_by_issue.get(issue.id, []))
        foods_include, foods_avoid = _split_food_links(food_links_by_issue.get(issue.id, []))

        results.append(
            issue.model_copy(
                update={
                    "related_symptoms": related,
                    "foods_to_include": foods_include,
                    "foods_to_avoid": foods_avoid,
                }
            )
        )

    return results


@router.get("/summary", response_model=list[HealthIssueSummary])
def list_health_issue_summaries() -> list[HealthIssueSummary]:
    """List health issues with only the fields needed for admin tables."""
    return [_parse_health_issue_summary(item) for item in store.list_entities("health_issues")]


@router.get("/{entity_id}", response_model=HealthIssue)
def get_health_issue(entity_id: str) -> HealthIssue:
    """Get a single health issue by ID"""
    raw = store.read_entity("health_issues", entity_id)
    if raw is None:
        raise_not_found("Health issue")

    issue = _parse_health_issue(raw)
    related = _links_for_disease(issue.id)
    foods_include, foods_avoid = _food_links_for_health_issue(issue.id)

    return issue.model_copy(
        update={
            "related_symptoms": related,
            "foods_to_include": foods_include,
            "foods_to_avoid": foods_avoid,
        }
    )


@router.post("", response_model=HealthIssue, status_code=201)
def create_health_issue(payload: HealthIssuePayload) -> HealthIssue:
    """Create a new health issue"""
    entity_id = payload.id or generate_health_issue_id(
        payload.name,
        store.list_entity_ids("health_issues"),
    )

    if store.read_entity("health_issues", entity_id) is not None:
        raise_conflict("Health issue already exists", entity_id)

    validate_health_issue_references(payload, store)
    _ensure_questions_column_if_needed(payload)

    metadata = Metadata(version=1, last_updated=datetime.now(timezone.utc))
    health_issue = HealthIssue(
        id=entity_id,
        metadata=metadata,
        **payload.model_dump(
            exclude={"id", "related_symptoms", "foods_to_include", "foods_to_avoid"}
        ),
        related_symptoms=[],
        foods_to_include=[],
        foods_to_avoid=[],
    )

    store.create_entity(
        "health_issues",
        entity_id,
        health_issue.model_dump(
            mode="json",
            exclude={"related_symptoms", "foods_to_include", "foods_to_avoid"},
        ),
    )

    related = _replace_disease_links(entity_id, payload.related_symptoms)
    foods_include, foods_avoid = _replace_food_links(
        entity_id,
        payload.foods_to_include,
        payload.foods_to_avoid,
    )

    return health_issue.model_copy(
        update={
            "related_symptoms": related,
            "foods_to_include": foods_include,
            "foods_to_avoid": foods_avoid,
        }
    )


@router.put("/{entity_id}", response_model=HealthIssue)
def update_health_issue(entity_id: str, payload: HealthIssuePayload) -> HealthIssue:
    """Update an existing health issue"""
    existing = store.read_entity("health_issues", entity_id)
    if existing is None:
        raise_not_found("Health issue")

    if payload.id and payload.id != entity_id:
        raise_bad_request("Health issue id cannot change")

    validate_health_issue_references(payload, store)
    _ensure_questions_column_if_needed(payload)

    current = _parse_health_issue(existing)
    payload = preserve_rich_content(payload, current)

    metadata = Metadata(
        version=current.metadata.version + 1,
        last_updated=datetime.now(timezone.utc),
    )
    health_issue = HealthIssue(
        id=entity_id,
        metadata=metadata,
        **payload.model_dump(
            exclude={"id", "related_symptoms", "foods_to_include", "foods_to_avoid"}
        ),
        related_symptoms=[],
        foods_to_include=[],
        foods_to_avoid=[],
    )

    store.update_entity(
        "health_issues",
        entity_id,
        health_issue.model_dump(
            mode="json",
            exclude={"related_symptoms", "foods_to_include", "foods_to_avoid"},
        ),
    )

    related = _replace_disease_links(entity_id, payload.related_symptoms)
    foods_include, foods_avoid = _replace_food_links(
        entity_id,
        payload.foods_to_include,
        payload.foods_to_avoid,
    )

    return health_issue.model_copy(
        update={
            "related_symptoms": related,
            "foods_to_include": foods_include,
            "foods_to_avoid": foods_avoid,
        }
    )


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_health_issue(entity_id: str) -> DeleteResult:
    """Delete a health issue"""
    existing = store.read_entity("health_issues", entity_id)
    if existing is None:
        raise_not_found("Health issue")

    references = cleanup_health_issue_references(entity_id, store)
    store.delete_entity("health_issues", entity_id)
    return build_delete_result("Health issue", references)
