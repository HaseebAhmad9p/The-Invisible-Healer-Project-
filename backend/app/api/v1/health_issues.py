from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from ...orchestrator import get_orchestrator

router = APIRouter(tags=["health-issues"])
logger = logging.getLogger(__name__)


class HealthIssueSuggestion(BaseModel):
    id: str
    name: str
    aliases: list[str] = Field(default_factory=list)


class LinkedEntity(BaseModel):
    id: str
    name: str


class IngredientDoc(BaseModel):
    ingredient: str
    amount: str = ""
    doc_html: Optional[str] = None
    doc_text: Optional[str] = None


class BaselineProductDocDetail(BaseModel):
    product_id: str
    product_name: str = ""
    doc_html: Optional[str] = None
    doc_text: Optional[str] = None
    ingredient_chunks: list[IngredientDoc] = Field(default_factory=list)
    dosage: Optional[str] = None


class BaselineRemedyDocDetail(BaseModel):
    remedy_id: str
    remedy_name: str = ""
    doc_html: Optional[str] = None
    doc_text: Optional[str] = None


class SymptomProductDoc(BaseModel):
    product_id: str
    product_name: str = ""
    ingredients: list[IngredientDoc] = Field(default_factory=list)
    dosage: Optional[str] = None


class SymptomRemedyDoc(BaseModel):
    remedy_id: str
    remedy_name: str = ""
    doc_html: Optional[str] = None
    doc_text: Optional[str] = None


class RelatedSymptom(BaseModel):
    symptom_id: str
    name: Optional[str] = None
    overview: Optional[str] = None
    weight: float = 0
    is_hallmark: bool = False
    typical: Optional[str] = None
    doc_hi_sym_html: Optional[str] = None
    doc_hi_sym_text: Optional[str] = None
    doc_ingredient_chunks: list[SymptomProductDoc] = Field(default_factory=list)
    doc_remedy_chunks: list[SymptomRemedyDoc] = Field(default_factory=list)


class HealthIssueDetail(BaseModel):
    id: str
    name: str
    overview: str
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    category_id: str
    category_name: Optional[str] = None
    category_doc_html: Optional[str] = None
    category_doc_text: Optional[str] = None
    why_do_i_have_html: Optional[str] = None
    why_do_i_have_text: Optional[str] = None
    aliases: list[str] = Field(default_factory=list)
    severity_class: Optional[str] = None
    status: Optional[str] = None
    red_flag_ids: list[str] = Field(default_factory=list)
    red_flags: list[LinkedEntity] = Field(default_factory=list)
    baseline_product_ids: list[str] = Field(default_factory=list)
    baseline_products: list[LinkedEntity] = Field(default_factory=list)
    baseline_product_docs: list[BaselineProductDocDetail] = Field(default_factory=list)
    baseline_remedy_ids: list[str] = Field(default_factory=list)
    baseline_remedies: list[LinkedEntity] = Field(default_factory=list)
    baseline_remedy_docs: list[BaselineRemedyDocDetail] = Field(default_factory=list)
    related_symptoms: list[RelatedSymptom] = Field(default_factory=list)
    foods_to_include: list[LinkedEntity] = Field(default_factory=list)
    foods_to_avoid: list[LinkedEntity] = Field(default_factory=list)


def _score_issue(query: str, issue: dict) -> int:
    name = (issue.get("name") or "").lower()
    aliases = [alias.lower() for alias in (issue.get("aliases") or [])]
    if not name:
        return 0

    if query == name:
        return 100
    if name.startswith(query):
        return 80
    if query in name:
        return 60

    best_alias_score = 0
    for alias in aliases:
        if query == alias:
            return 90
        if alias.startswith(query):
            best_alias_score = max(best_alias_score, 70)
        elif query in alias:
            best_alias_score = max(best_alias_score, 50)

    word_score = 0
    for word in query.split():
        if len(word) >= 3 and word in name:
            word_score += 10

    return max(best_alias_score, word_score)


def _fetch_name_map(dataset: list[dict], ids: list[str]) -> dict[str, str]:
    if not ids:
        return {}
    wanted = set(ids)
    name_map: dict[str, str] = {}
    for item in dataset:
        item_id = item.get("id")
        if item_id in wanted:
            name_map[item_id] = item.get("name") or ""
    return name_map


@router.get("/health-issues", response_model=list[HealthIssueSuggestion])
def list_health_issues(
    q: Optional[str] = Query(None, max_length=80),
    limit: int = Query(24, ge=1, le=200),
) -> list[HealthIssueSuggestion]:
    orchestrator = get_orchestrator()
    query = (q or "").strip().lower()

    issues = orchestrator.get_dataset("health_issues")

    issues = [issue for issue in issues if issue.get("status") == "published"]

    if query:
        scored = []
        for issue in issues:
            score = _score_issue(query, issue)
            if score > 0:
                scored.append((score, issue))
        scored.sort(key=lambda item: (-item[0], (item[1].get("name") or "").lower()))
        issues = [issue for _, issue in scored]
    else:
        issues.sort(key=lambda item: (item.get("name") or "").lower())

    suggestions: list[HealthIssueSuggestion] = []
    for issue in issues[:limit]:
        suggestions.append(
            HealthIssueSuggestion(
                id=issue.get("id", ""),
                name=issue.get("name", ""),
                aliases=issue.get("aliases") or [],
            )
        )

    return suggestions


def _fetch_full_items(dataset: list[dict], ids: list[str]) -> dict[str, dict]:
    """Fetch full item data for a list of IDs."""
    if not ids:
        return {}
    wanted = set(ids)
    return {item.get("id"): item for item in dataset if item.get("id") in wanted}


@router.get("/health-issues/{issue_id}", response_model=HealthIssueDetail)
def get_health_issue(issue_id: str) -> HealthIssueDetail:
    orchestrator = get_orchestrator()
    issue = orchestrator.get_by_id("health_issues", issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Health issue not found.")
    if issue.get("status") != "published":
        raise HTTPException(status_code=404, detail="Health issue not found.")

    # Category info
    category_id = issue.get("category_id")
    categories = orchestrator.get_dataset("categories")
    category_map = _fetch_name_map(categories, [category_id] if category_id else [])
    category_name = category_map.get(category_id)

    # Get product and remedy datasets for name lookups
    products_dataset = orchestrator.get_dataset("products")
    remedies_dataset = orchestrator.get_dataset("remedies")
    symptoms_dataset = orchestrator.get_dataset("symptoms")

    baseline_remedy_ids = issue.get("baseline_remedy_ids") or []
    baseline_product_ids = issue.get("baseline_product_ids") or []
    red_flag_ids = issue.get("red_flag_ids") or []

    product_map = _fetch_full_items(products_dataset, baseline_product_ids)
    remedy_map = _fetch_full_items(remedies_dataset, baseline_remedy_ids)
    product_name_map = {pid: p.get("name", "") for pid, p in product_map.items()}
    remedy_name_map = {rid: r.get("name", "") for rid, r in remedy_map.items()}
    remedy_name_map_all = {r.get("id"): r.get("name", "") for r in remedies_dataset if r.get("id")}
    red_flag_name_map = _fetch_name_map(orchestrator.get_dataset("red_flags"), red_flag_ids)

    # Build baseline product docs with ingredient chunks
    baseline_product_docs_raw = issue.get("baseline_product_docs") or []
    baseline_product_docs: list[BaselineProductDocDetail] = []
    for doc in baseline_product_docs_raw:
        product_id = doc.get("product_id", "")
        ingredient_chunks = []
        for chunk in doc.get("ingredient_chunks") or []:
            ingredient_chunks.append(IngredientDoc(
                ingredient=chunk.get("ingredient", ""),
                amount=chunk.get("amount", ""),
                doc_html=chunk.get("doc_html"),
                doc_text=chunk.get("doc_text"),
            ))
        baseline_product_docs.append(BaselineProductDocDetail(
            product_id=product_id,
            product_name=product_name_map.get(product_id, ""),
            doc_html=doc.get("doc_html"),
            doc_text=doc.get("doc_text"),
            ingredient_chunks=ingredient_chunks,
            dosage=doc.get("dosage"),
        ))

    # Build baseline remedy docs
    baseline_remedy_docs_raw = issue.get("baseline_remedy_docs") or []
    baseline_remedy_docs: list[BaselineRemedyDocDetail] = []
    for doc in baseline_remedy_docs_raw:
        remedy_id = doc.get("remedy_id", "")
        baseline_remedy_docs.append(BaselineRemedyDocDetail(
            remedy_id=remedy_id,
            remedy_name=remedy_name_map.get(remedy_id, ""),
            doc_html=doc.get("doc_html"),
            doc_text=doc.get("doc_text"),
        ))

    # Build related symptoms with documentation
    related_symptoms: list[RelatedSymptom] = []
    links = orchestrator.get_dataset("disease_symptoms")
    symptom_links = [link for link in links if link.get("disease_id") == issue_id]
    symptom_ids = [link.get("symptom_id") for link in symptom_links if link.get("symptom_id")]
    symptom_map = _fetch_full_items(symptoms_dataset, symptom_ids)

    for link in symptom_links:
        symptom_id = link.get("symptom_id")
        if not symptom_id:
            continue

        symptom_data = symptom_map.get(symptom_id, {})

        # Build symptom-specific product docs
        doc_ingredient_chunks: list[SymptomProductDoc] = []
        for chunk in link.get("doc_ingredient_chunks") or []:
            product_id = chunk.get("product_id", "")
            ingredients = []
            for ing in chunk.get("ingredients") or []:
                ingredients.append(IngredientDoc(
                    ingredient=ing.get("ingredient", ""),
                    amount=ing.get("amount", ""),
                    doc_html=ing.get("doc_html"),
                    doc_text=ing.get("doc_text"),
                ))
            doc_ingredient_chunks.append(SymptomProductDoc(
                product_id=product_id,
                product_name=product_name_map.get(product_id, ""),
                ingredients=ingredients,
                dosage=chunk.get("dosage"),
            ))

        # Build symptom-specific remedy docs
        doc_remedy_chunks: list[SymptomRemedyDoc] = []
        for chunk in link.get("doc_remedy_chunks") or []:
            remedy_id = chunk.get("remedy_id", "")
            doc_remedy_chunks.append(
                SymptomRemedyDoc(
                    remedy_id=remedy_id,
                    remedy_name=remedy_name_map_all.get(remedy_id, ""),
                    doc_html=chunk.get("doc_html"),
                    doc_text=chunk.get("doc_text"),
                )
            )

        related_symptoms.append(
            RelatedSymptom(
                symptom_id=symptom_id,
                name=symptom_data.get("name"),
                overview=symptom_data.get("overview"),
                weight=link.get("weight") or 0,
                is_hallmark=bool(link.get("is_hallmark")),
                typical=link.get("typical"),
                doc_hi_sym_html=link.get("doc_hi_sym_html"),
                doc_hi_sym_text=link.get("doc_hi_sym_text"),
                doc_ingredient_chunks=doc_ingredient_chunks,
                doc_remedy_chunks=doc_remedy_chunks,
            )
        )

    baseline_remedies = [
        LinkedEntity(id=item_id, name=remedy_name_map.get(item_id, "")) for item_id in baseline_remedy_ids
    ]
    baseline_products = [
        LinkedEntity(id=item_id, name=product_name_map.get(item_id, "")) for item_id in baseline_product_ids
    ]
    red_flags = [LinkedEntity(id=item_id, name=red_flag_name_map.get(item_id, "")) for item_id in red_flag_ids]

    foods_to_include: list[LinkedEntity] = []
    foods_to_avoid: list[LinkedEntity] = []
    food_links = orchestrator.get_dataset("health_issue_foods")
    food_links = [link for link in food_links if link.get("health_issue_id") == issue_id]
    food_ids = [link.get("food_id") for link in food_links if link.get("food_id")]
    food_name_map = _fetch_name_map(orchestrator.get_dataset("foods"), food_ids)
    for link in food_links:
        food_id = link.get("food_id")
        if not food_id:
            continue
        entry = LinkedEntity(id=food_id, name=food_name_map.get(food_id, ""))
        if link.get("relationship_type") == "avoid":
            foods_to_avoid.append(entry)
        else:
            foods_to_include.append(entry)

    return HealthIssueDetail(
        id=issue.get("id", ""),
        name=issue.get("name", ""),
        overview=issue.get("overview", ""),
        content_html=issue.get("content_html"),
        content_text=issue.get("content_text"),
        category_id=issue.get("category_id", ""),
        category_name=category_name,
        category_doc_html=issue.get("category_doc_html"),
        category_doc_text=issue.get("category_doc_text"),
        why_do_i_have_html=issue.get("why_do_i_have_html"),
        why_do_i_have_text=issue.get("why_do_i_have_text"),
        aliases=issue.get("aliases") or [],
        severity_class=issue.get("severity_class"),
        status=issue.get("status"),
        red_flag_ids=red_flag_ids,
        red_flags=red_flags,
        baseline_product_ids=baseline_product_ids,
        baseline_products=baseline_products,
        baseline_product_docs=baseline_product_docs,
        baseline_remedy_ids=baseline_remedy_ids,
        baseline_remedies=baseline_remedies,
        baseline_remedy_docs=baseline_remedy_docs,
        related_symptoms=related_symptoms,
        foods_to_include=foods_to_include,
        foods_to_avoid=foods_to_avoid,
    )
