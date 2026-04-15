from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import ValidationError

from ...schemas.admin.health_issues import DiseaseSymptomLink
from ...services.storage.supabase_store import get_supabase_store
from ...services.validators.referential import validate_disease_symptom_links

router = APIRouter(prefix="/links", tags=["admin-links"])

store = get_supabase_store()


def _parse_links(raw: list[dict], model_cls):
    try:
        return [model_cls.model_validate(item) for item in raw]
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Invalid link data", "errors": exc.errors()},
        ) from exc


@router.get("/disease-symptoms", response_model=list[DiseaseSymptomLink])
def list_disease_symptoms() -> list[DiseaseSymptomLink]:
    raw = store.read_links("disease_symptoms.json")
    return _parse_links(raw, DiseaseSymptomLink)


@router.put("/disease-symptoms", response_model=list[DiseaseSymptomLink])
def replace_disease_symptoms(links: list[DiseaseSymptomLink]) -> list[DiseaseSymptomLink]:
    validate_disease_symptom_links(links, store)
    store.write_links("disease_symptoms.json", [link.model_dump(mode="json") for link in links])
    return links
