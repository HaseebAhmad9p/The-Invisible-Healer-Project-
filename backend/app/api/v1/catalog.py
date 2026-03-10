from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from ...orchestrator import get_orchestrator
from ...services.storage.supabase_store import get_supabase_store

router = APIRouter(tags=["catalog"])
logger = logging.getLogger(__name__)


class SymptomSummary(BaseModel):
    id: str
    name: str
    synonyms: list[str] = Field(default_factory=list)


class RemedySummary(BaseModel):
    id: str
    name: str
    action_type: Optional[str] = None


class ProductSummary(BaseModel):
    id: str
    name: str
    brand: Optional[str] = None


class LinkedSymptom(BaseModel):
    symptom_id: str
    name: Optional[str] = None
    priority: Optional[int] = None
    notes: Optional[str] = None


class SymptomDetail(BaseModel):
    id: str
    name: str
    overview: str
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    category_id: str
    category_name: Optional[str] = None
    patient_phrases: list[str] = Field(default_factory=list)
    synonyms: list[str] = Field(default_factory=list)
    baseline_priority: Optional[int] = None


class RemedyDetail(BaseModel):
    id: str
    name: str
    category_id: str
    category_name: Optional[str] = None
    action_type: Optional[str] = None
    instructions: str
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    dosage_amount: Optional[str] = None
    duration: Optional[str] = None
    warnings: list[str] = Field(default_factory=list)
    linked_symptoms: list[LinkedSymptom] = Field(default_factory=list)


class ProductDetail(BaseModel):
    id: str
    name: str
    category_id: str
    category_name: Optional[str] = None
    brand: Optional[str] = None
    npn: Optional[str] = None
    formulation: list[dict] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    image_urls: list[str] = Field(default_factory=list)
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    recommended_dosage: Optional[str] = None
    duration_of_use: Optional[str] = None
    directions: Optional[str] = None
    flags: dict = Field(default_factory=dict)
    linked_symptoms: list[LinkedSymptom] = Field(default_factory=list)


class CategorySummary(BaseModel):
    id: str
    name: str
    description: Optional[str] = None


class CategoryDetail(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    status: Optional[str] = None
    content_html: Optional[str] = None
    content_text: Optional[str] = None


class FoodSummary(BaseModel):
    id: str
    name: str
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    aliases: list[str] = Field(default_factory=list)
    image_url: Optional[str] = None


class FoodSymptomLink(BaseModel):
    symptom_id: str
    name: Optional[str] = None
    relationship_type: Optional[str] = None
    priority: Optional[int] = None
    reason: Optional[str] = None


class FoodDetail(BaseModel):
    id: str
    name: str
    overview: str
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    aliases: list[str] = Field(default_factory=list)
    benefits: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    nutritional_context: dict = Field(default_factory=dict)
    preparation_tips: Optional[str] = None
    serving_suggestions: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    image_url: Optional[str] = None
    status: Optional[str] = None
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    linked_symptoms: list[FoodSymptomLink] = Field(default_factory=list)


class DoctorLinkedHealthIssue(BaseModel):
    id: str
    name: str


class DoctorSummary(BaseModel):
    id: str
    name: str
    photo_url: Optional[str] = None
    department: Optional[str] = None
    departments: list[str] = Field(default_factory=list)
    intro: Optional[str] = None
    health_issues: list[DoctorLinkedHealthIssue] = Field(default_factory=list)
    booking_url: Optional[str] = None


class DoctorDetail(BaseModel):
    id: str
    name: str
    photo_url: Optional[str] = None
    department: Optional[str] = None
    departments: list[str] = Field(default_factory=list)
    intro: Optional[str] = None
    credentials: Optional[str] = None
    health_issues: list[DoctorLinkedHealthIssue] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    country: Optional[str] = None
    city: Optional[str] = None
    consultation_modes: list[str] = Field(default_factory=list)
    consultation_fee_note: Optional[str] = None
    booking_url: Optional[str] = None
    years_experience: Optional[int] = None


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _as_text_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [_clean_text(item) for item in value if _clean_text(item)]
    if isinstance(value, tuple):
        return [_clean_text(item) for item in value if _clean_text(item)]
    text = _clean_text(value)
    return [text] if text else []


def _doctor_display_name(doctor: dict) -> str:
    return _clean_text(doctor.get("display_name")) or _clean_text(doctor.get("full_name")) or "Doctor"


def _doctor_sort_key(doctor: dict) -> tuple[int, int, str]:
    featured_rank = 0 if bool(doctor.get("is_featured")) else 1
    try:
        sort_order = int(doctor.get("sort_order") or 0)
    except (TypeError, ValueError):
        sort_order = 0
    return featured_rank, sort_order, _doctor_display_name(doctor).lower()


def _doctor_departments(doctor: dict, category_name_map: dict[str, str]) -> list[str]:
    departments: list[str] = []
    seen: set[str] = set()
    for category_id in _as_text_list(doctor.get("specialty_category_ids")):
        name = category_name_map.get(category_id) or category_id
        key = name.lower()
        if key in seen:
            continue
        departments.append(name)
        seen.add(key)
    return departments


def _doctor_health_issues(doctor: dict, issue_name_map: dict[str, str]) -> list[DoctorLinkedHealthIssue]:
    linked: list[DoctorLinkedHealthIssue] = []
    seen: set[str] = set()
    for issue_id in _as_text_list(doctor.get("health_issue_ids")):
        if issue_id in seen:
            continue
        linked.append(DoctorLinkedHealthIssue(id=issue_id, name=issue_name_map.get(issue_id) or issue_id))
        seen.add(issue_id)
    return linked


def _score_match(query: str, name: str, aliases: list[str] | None = None) -> int:
    name = (name or "").lower()
    if not name:
        return 0

    if query == name:
        return 100
    if name.startswith(query):
        return 80
    if query in name:
        return 60

    best_alias_score = 0
    for alias in aliases or []:
        alias = alias.lower()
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


def _fetch_category_name(categories: list[dict], category_id: Optional[str]) -> Optional[str]:
    if not category_id:
        return None
    for category in categories:
        if category.get("id") == category_id:
            return category.get("name") or None
    return None


def _fetch_food_category_name(food_categories: list[dict], category_id: Optional[str]) -> Optional[str]:
    if not category_id:
        return None
    for category in food_categories:
        if category.get("id") == category_id:
            return category.get("name") or None
    return None


def _fetch_name_map(dataset: list[dict], ids: list[str]) -> dict[str, str]:
    if not ids:
        return {}
    wanted = set(ids)
    name_map: dict[str, str] = {}
    for row in dataset:
        row_id = row.get("id")
        if row_id in wanted:
            name_map[row_id] = row.get("name") or ""
    return name_map


def _enrich_linked_symptoms(links: list[dict], symptoms: list[dict]) -> list[LinkedSymptom]:
    symptom_ids = [link.get("symptom_id") for link in links if link.get("symptom_id")]
    name_map = _fetch_name_map(symptoms, symptom_ids)
    enriched: list[LinkedSymptom] = []
    for link in links:
        symptom_id = link.get("symptom_id")
        if not symptom_id:
            continue
        enriched.append(
            LinkedSymptom(
                symptom_id=symptom_id,
                name=name_map.get(symptom_id),
                priority=link.get("priority"),
                notes=link.get("notes"),
            )
        )
    return enriched


def _links_from_symptoms(symptoms: list[dict], link_key: str, entity_id: str, id_field: str) -> list[dict]:
    links: list[dict] = []
    for symptom in symptoms:
        for link in symptom.get(link_key) or []:
            if link.get(id_field) == entity_id:
                links.append(
                    {
                        "symptom_id": symptom.get("id"),
                        "priority": link.get("priority"),
                        "notes": link.get("notes"),
                    }
                )
    links.sort(key=lambda item: item.get("priority") or 999)
    return links


@router.get("/symptoms", response_model=list[SymptomSummary])
def list_symptoms(
    q: Optional[str] = Query(None, max_length=80),
    limit: int = Query(200, ge=1, le=200),
) -> list[SymptomSummary]:
    orchestrator = get_orchestrator()
    query = (q or "").strip().lower()
    symptoms = orchestrator.get_dataset("symptoms")

    if query:
        scored: list[tuple[int, dict]] = []
        for symptom in symptoms:
            aliases = (symptom.get("synonyms") or []) + (symptom.get("patient_phrases") or [])
            score = _score_match(query, symptom.get("name") or "", aliases)
            if score > 0:
                scored.append((score, symptom))
        scored.sort(key=lambda item: (-item[0], (item[1].get("name") or "").lower()))
        symptoms = [item for _, item in scored]
    else:
        symptoms.sort(key=lambda item: (item.get("name") or "").lower())

    results: list[SymptomSummary] = []
    for symptom in symptoms[:limit]:
        results.append(
            SymptomSummary(
                id=symptom.get("id", ""),
                name=symptom.get("name", ""),
                synonyms=symptom.get("synonyms") or [],
            )
        )
    return results


@router.get("/symptoms/{symptom_id}", response_model=SymptomDetail)
def get_symptom(symptom_id: str) -> SymptomDetail:
    orchestrator = get_orchestrator()
    symptom = orchestrator.get_by_id("symptoms", symptom_id)
    if not symptom:
        raise HTTPException(status_code=404, detail="Symptom not found.")
    categories = orchestrator.get_dataset("categories")
    category_name = _fetch_category_name(categories, symptom.get("category_id"))

    return SymptomDetail(
        id=symptom.get("id", ""),
        name=symptom.get("name", ""),
        overview=symptom.get("overview", ""),
        content_html=symptom.get("content_html"),
        content_text=symptom.get("content_text"),
        category_id=symptom.get("category_id", ""),
        category_name=category_name,
        patient_phrases=symptom.get("patient_phrases") or [],
        synonyms=symptom.get("synonyms") or [],
        baseline_priority=symptom.get("baseline_priority"),
    )


@router.get("/remedies", response_model=list[RemedySummary])
def list_remedies(
    q: Optional[str] = Query(None, max_length=80),
    limit: int = Query(200, ge=1, le=200),
) -> list[RemedySummary]:
    orchestrator = get_orchestrator()
    query = (q or "").strip().lower()
    remedies = orchestrator.get_dataset("remedies")

    if query:
        scored: list[tuple[int, dict]] = []
        for remedy in remedies:
            score = _score_match(query, remedy.get("name") or "")
            if score > 0:
                scored.append((score, remedy))
        scored.sort(key=lambda item: (-item[0], (item[1].get("name") or "").lower()))
        remedies = [item for _, item in scored]
    else:
        remedies.sort(key=lambda item: (item.get("name") or "").lower())

    results: list[RemedySummary] = []
    for remedy in remedies[:limit]:
        results.append(
            RemedySummary(
                id=remedy.get("id", ""),
                name=remedy.get("name", ""),
                action_type=remedy.get("action_type"),
            )
        )
    return results


@router.get("/remedies/{remedy_id}", response_model=RemedyDetail)
def get_remedy(remedy_id: str) -> RemedyDetail:
    orchestrator = get_orchestrator()
    remedy = orchestrator.get_by_id("remedies", remedy_id)
    if not remedy:
        raise HTTPException(status_code=404, detail="Remedy not found.")
    categories = orchestrator.get_dataset("categories")
    category_name = _fetch_category_name(categories, remedy.get("category_id"))
    symptoms = orchestrator.get_dataset("symptoms")
    linked_symptoms = _enrich_linked_symptoms(
        _links_from_symptoms(symptoms, "linked_remedies", remedy_id, "remedy_id"),
        symptoms,
    )

    return RemedyDetail(
        id=remedy.get("id", ""),
        name=remedy.get("name", ""),
        category_id=remedy.get("category_id", ""),
        category_name=category_name,
        action_type=remedy.get("action_type"),
        instructions=remedy.get("instructions", ""),
        content_html=remedy.get("content_html"),
        content_text=remedy.get("content_text"),
        dosage_amount=remedy.get("dosage_amount"),
        duration=remedy.get("duration"),
        warnings=remedy.get("warnings") or [],
        linked_symptoms=linked_symptoms,
    )


@router.get("/products", response_model=list[ProductSummary])
def list_products(
    q: Optional[str] = Query(None, max_length=80),
    limit: int = Query(200, ge=1, le=200),
) -> list[ProductSummary]:
    orchestrator = get_orchestrator()
    query = (q or "").strip().lower()
    products = orchestrator.get_dataset("products")

    if query:
        scored: list[tuple[int, dict]] = []
        for product in products:
            score = _score_match(query, product.get("name") or "")
            if score > 0:
                scored.append((score, product))
        scored.sort(key=lambda item: (-item[0], (item[1].get("name") or "").lower()))
        products = [item for _, item in scored]
    else:
        products.sort(key=lambda item: (item.get("name") or "").lower())

    results: list[ProductSummary] = []
    for product in products[:limit]:
        results.append(
            ProductSummary(
                id=product.get("id", ""),
                name=product.get("name", ""),
                brand=product.get("brand"),
            )
        )
    return results


@router.get("/products/{product_id}", response_model=ProductDetail)
def get_product(product_id: str) -> ProductDetail:
    orchestrator = get_orchestrator()
    product = orchestrator.get_by_id("products", product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    categories = orchestrator.get_dataset("categories")
    category_name = _fetch_category_name(categories, product.get("category_id"))
    symptoms = orchestrator.get_dataset("symptoms")
    linked_symptoms = _enrich_linked_symptoms(
        _links_from_symptoms(symptoms, "linked_products", product_id, "product_id"),
        symptoms,
    )

    return ProductDetail(
        id=product.get("id", ""),
        name=product.get("name", ""),
        category_id=product.get("category_id", ""),
        category_name=category_name,
        brand=product.get("brand"),
        npn=product.get("npn"),
        formulation=product.get("formulation") or [],
        warnings=product.get("warnings") or [],
        image_urls=product.get("image_urls") or [],
        content_html=product.get("content_html"),
        content_text=product.get("content_text"),
        recommended_dosage=product.get("recommended_dosage"),
        duration_of_use=product.get("duration_of_use"),
        directions=product.get("directions"),
        flags=product.get("flags") or {},
        linked_symptoms=linked_symptoms,
    )


@router.get("/categories", response_model=list[CategorySummary])
def list_categories(
    q: Optional[str] = Query(None, max_length=80),
    limit: int = Query(200, ge=1, le=200),
) -> list[CategorySummary]:
    orchestrator = get_orchestrator()
    query = (q or "").strip().lower()
    categories = orchestrator.get_dataset("categories")

    categories = [category for category in categories if category.get("status") != "deprecated"]

    if query:
        scored: list[tuple[int, dict]] = []
        for category in categories:
            aliases = [category.get("description")] if category.get("description") else []
            score = _score_match(query, category.get("name") or "", aliases)
            if score > 0:
                scored.append((score, category))
        scored.sort(key=lambda item: (-item[0], (item[1].get("name") or "").lower()))
        categories = [item for _, item in scored]
    else:
        categories.sort(key=lambda item: (item.get("name") or "").lower())

    results: list[CategorySummary] = []
    for category in categories[:limit]:
        results.append(
            CategorySummary(
                id=category.get("id", ""),
                name=category.get("name", ""),
                description=category.get("description"),
            )
        )
    return results


@router.get("/categories/{category_id}", response_model=CategoryDetail)
def get_category(category_id: str) -> CategoryDetail:
    orchestrator = get_orchestrator()
    category = orchestrator.get_by_id("categories", category_id)
    if not category or category.get("status") == "deprecated":
        raise HTTPException(status_code=404, detail="Category not found.")

    return CategoryDetail(
        id=category.get("id", ""),
        name=category.get("name", ""),
        description=category.get("description"),
        status=category.get("status"),
        content_html=category.get("content_html"),
        content_text=category.get("content_text"),
    )


@router.get("/foods", response_model=list[FoodSummary])
def list_foods(
    q: Optional[str] = Query(None, max_length=80),
    limit: int = Query(200, ge=1, le=200),
) -> list[FoodSummary]:
    orchestrator = get_orchestrator()
    query = (q or "").strip().lower()
    foods = orchestrator.get_dataset("foods")
    foods = [food for food in foods if food.get("status") == "published"]

    if query:
        scored: list[tuple[int, dict]] = []
        for food in foods:
            aliases = food.get("aliases") or []
            score = _score_match(query, food.get("name") or "", aliases)
            if score > 0:
                scored.append((score, food))
        scored.sort(key=lambda item: (-item[0], (item[1].get("name") or "").lower()))
        foods = [item for _, item in scored]
    else:
        foods.sort(key=lambda item: (item.get("name") or "").lower())

    food_categories = orchestrator.get_dataset("food_categories")
    category_map = _fetch_name_map(food_categories, [food.get("category_id") for food in foods if food.get("category_id")])

    results: list[FoodSummary] = []
    for food in foods[:limit]:
        category_id = food.get("category_id")
        results.append(
            FoodSummary(
                id=food.get("id", ""),
                name=food.get("name", ""),
                category_id=category_id,
                category_name=category_map.get(category_id),
                aliases=food.get("aliases") or [],
                image_url=food.get("image_url"),
            )
        )
    return results


@router.get("/foods/{food_id}", response_model=FoodDetail)
def get_food(food_id: str) -> FoodDetail:
    orchestrator = get_orchestrator()
    food = orchestrator.get_by_id("foods", food_id)
    if not food or food.get("status") != "published":
        raise HTTPException(status_code=404, detail="Food not found.")

    food_categories = orchestrator.get_dataset("food_categories")
    category_name = _fetch_food_category_name(food_categories, food.get("category_id"))

    links = orchestrator.get_dataset("food_symptoms")
    food_links = [link for link in links if link.get("food_id") == food_id]
    symptom_ids = [link.get("symptom_id") for link in food_links if link.get("symptom_id")]
    symptom_name_map = _fetch_name_map(orchestrator.get_dataset("symptoms"), symptom_ids)
    linked_symptoms: list[FoodSymptomLink] = []
    for link in food_links:
        symptom_id = link.get("symptom_id")
        if not symptom_id:
            continue
        linked_symptoms.append(
            FoodSymptomLink(
                symptom_id=symptom_id,
                name=symptom_name_map.get(symptom_id),
                relationship_type=link.get("relationship_type"),
                priority=link.get("priority"),
                reason=link.get("reason"),
            )
        )

    return FoodDetail(
        id=food.get("id", ""),
        name=food.get("name", ""),
        overview=food.get("overview", ""),
        category_id=food.get("category_id"),
        category_name=category_name,
        aliases=food.get("aliases") or [],
        benefits=food.get("benefits") or [],
        risks=food.get("risks") or [],
        nutritional_context=food.get("nutritional_context") or {},
        preparation_tips=food.get("preparation_tips"),
        serving_suggestions=food.get("serving_suggestions"),
        tags=food.get("tags") or [],
        image_url=food.get("image_url"),
        status=food.get("status"),
        content_html=food.get("content_html"),
        content_text=food.get("content_text"),
        linked_symptoms=linked_symptoms,
    )


@router.get("/doctors", response_model=list[DoctorSummary])
def list_doctors(
    q: Optional[str] = Query(None, max_length=80),
    health_issue_id: Optional[str] = Query(None, description="Filter by health issue"),
    specialty_category_id: Optional[str] = Query(None, description="Filter by specialty category"),
    limit: int = Query(200, ge=1, le=200),
) -> list[DoctorSummary]:
    orchestrator = get_orchestrator()
    store = get_supabase_store()
    query = (q or "").strip().lower()

    doctors = store.list_entities("doctors")
    categories = orchestrator.get_dataset("categories")
    health_issues = [
        issue for issue in orchestrator.get_dataset("health_issues") if issue.get("status") == "published"
    ]
    category_name_map = {
        _clean_text(category.get("id")): _clean_text(category.get("name"))
        for category in categories
        if _clean_text(category.get("id"))
    }
    issue_name_map = {
        _clean_text(issue.get("id")): _clean_text(issue.get("name"))
        for issue in health_issues
        if _clean_text(issue.get("id"))
    }

    filtered: list[dict] = []
    for doctor in doctors:
        status = _clean_text(doctor.get("status")).lower()
        if status and status != "active":
            continue

        doctor_issue_ids = _as_text_list(doctor.get("health_issue_ids"))
        doctor_category_ids = _as_text_list(doctor.get("specialty_category_ids"))

        if health_issue_id and health_issue_id not in doctor_issue_ids:
            continue
        if specialty_category_id and specialty_category_id not in doctor_category_ids:
            continue

        departments = _doctor_departments(doctor, category_name_map)
        linked_issues = _doctor_health_issues(doctor, issue_name_map)
        if query:
            haystack = " ".join(
                [
                    _doctor_display_name(doctor),
                    _clean_text(doctor.get("bio")),
                    " ".join(departments),
                    " ".join(item.name for item in linked_issues),
                ]
            ).lower()
            if query not in haystack:
                continue

        filtered.append(doctor)

    filtered.sort(key=_doctor_sort_key)

    results: list[DoctorSummary] = []
    for doctor in filtered[:limit]:
        departments = _doctor_departments(doctor, category_name_map)
        linked_issues = _doctor_health_issues(doctor, issue_name_map)
        results.append(
            DoctorSummary(
                id=_clean_text(doctor.get("id")),
                name=_doctor_display_name(doctor),
                photo_url=_clean_text(doctor.get("photo_url")) or None,
                department=departments[0] if departments else None,
                departments=departments,
                intro=_clean_text(doctor.get("bio")) or None,
                health_issues=linked_issues,
                booking_url=_clean_text(doctor.get("booking_url")) or None,
            )
        )

    return results


@router.get("/doctors/{doctor_id}", response_model=DoctorDetail)
def get_doctor(doctor_id: str) -> DoctorDetail:
    orchestrator = get_orchestrator()
    store = get_supabase_store()
    doctor = store.read_entity("doctors", doctor_id)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found.")
    status = _clean_text(doctor.get("status")).lower()
    if status and status != "active":
        raise HTTPException(status_code=404, detail="Doctor not found.")

    categories = orchestrator.get_dataset("categories")
    health_issues = [
        issue for issue in orchestrator.get_dataset("health_issues") if issue.get("status") == "published"
    ]
    category_name_map = {
        _clean_text(category.get("id")): _clean_text(category.get("name"))
        for category in categories
        if _clean_text(category.get("id"))
    }
    issue_name_map = {
        _clean_text(issue.get("id")): _clean_text(issue.get("name"))
        for issue in health_issues
        if _clean_text(issue.get("id"))
    }

    departments = _doctor_departments(doctor, category_name_map)
    linked_issues = _doctor_health_issues(doctor, issue_name_map)

    years_experience: Optional[int] = None
    try:
        if doctor.get("years_experience") is not None:
            years_experience = int(doctor.get("years_experience"))
    except (TypeError, ValueError):
        years_experience = None

    return DoctorDetail(
        id=_clean_text(doctor.get("id")),
        name=_doctor_display_name(doctor),
        photo_url=_clean_text(doctor.get("photo_url")) or None,
        department=departments[0] if departments else None,
        departments=departments,
        intro=_clean_text(doctor.get("bio")) or None,
        credentials=_clean_text(doctor.get("credentials")) or None,
        health_issues=linked_issues,
        languages=_as_text_list(doctor.get("languages")),
        country=_clean_text(doctor.get("country")) or None,
        city=_clean_text(doctor.get("city")) or None,
        consultation_modes=_as_text_list(doctor.get("consultation_modes")),
        consultation_fee_note=_clean_text(doctor.get("consultation_fee_note")) or None,
        booking_url=_clean_text(doctor.get("booking_url")) or None,
        years_experience=years_experience,
    )
