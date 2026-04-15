from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter

from ..base import (
    clean_optional_text,
    clean_text_list,
    build_delete_result,
    parse_entity,
    raise_bad_request,
    raise_conflict,
    raise_not_found,
)
from ..utils import generate_product_id, preserve_rich_content
from ...schemas.admin.common import DeleteResult, Metadata
from ...schemas.admin.products import Product, ProductFlags, ProductFormulationItem, ProductPayload
from ...services.storage.supabase_store import get_supabase_store
from ...services.validators.referential import cleanup_product_references, validate_product_references

router = APIRouter(prefix="/products", tags=["admin-products"])

store = get_supabase_store()


def _parse_product(raw: dict) -> Product:
    # Ensure list fields exist for backward compatibility
    raw.pop("linked_symptoms", None)
    if not isinstance(raw.get("warnings"), list):
        raw["warnings"] = []
    if not isinstance(raw.get("formulation"), list):
        raw["formulation"] = []
    if not isinstance(raw.get("image_urls"), list):
        raw["image_urls"] = []
    return parse_entity(Product, raw, "product")


def _clean_formulation(items: list[ProductFormulationItem]) -> list[ProductFormulationItem]:
    return [
        ProductFormulationItem(ingredient=item.ingredient.strip(), amount=item.amount.strip())
        for item in items
    ]


@router.get("", response_model=list[Product])
def list_products(category_id: Optional[str] = None, symptom_id: Optional[str] = None) -> list[Product]:
    items = store.list_entities("products")
    products = [_parse_product(item) for item in items]

    if category_id:
        products = [product for product in products if product.category_id == category_id]

    if symptom_id:
        symptom_raw = store.read_entity("symptoms", symptom_id)
        if symptom_raw is None:
            raise_not_found("Symptom")
        linked = symptom_raw.get("linked_products") or []
        linked_ids = {link.get("product_id") for link in linked if link.get("product_id")}
        products = [product for product in products if product.id in linked_ids]

    return products


@router.get("/{entity_id}", response_model=Product)
def get_product(entity_id: str) -> Product:
    raw = store.read_entity("products", entity_id)
    if raw is None:
        raise_not_found("Product")
    return _parse_product(raw)


@router.post("", response_model=Product, status_code=201)
def create_product(payload: ProductPayload) -> Product:
    entity_id = payload.id or generate_product_id(payload.name, store.list_entity_ids("products"))
    if store.read_entity("products", entity_id) is not None:
        raise_conflict("Product already exists", entity_id)

    validate_product_references(payload, store)
    metadata = Metadata(version=1, last_updated=datetime.now(timezone.utc))
    product = Product(
        id=entity_id,
        name=payload.name.strip(),
        category_id=payload.category_id.strip(),
        brand=clean_optional_text(payload.brand),
        npn=clean_optional_text(payload.npn),
        content_html=clean_optional_text(payload.content_html),
        content_text=clean_optional_text(payload.content_text),
        content_json=payload.content_json,
        image_urls=clean_text_list(payload.image_urls),
        formulation=_clean_formulation(payload.formulation),
        warnings=clean_text_list(payload.warnings),
        recommended_dosage=clean_optional_text(payload.recommended_dosage),
        duration_of_use=clean_optional_text(payload.duration_of_use),
        directions=clean_optional_text(payload.directions),
        flags=payload.flags or ProductFlags(),
        metadata=metadata,
    )
    store.create_entity("products", entity_id, product.model_dump(mode="json"))
    return product


@router.put("/{entity_id}", response_model=Product)
def update_product(entity_id: str, payload: ProductPayload) -> Product:
    existing = store.read_entity("products", entity_id)
    if existing is None:
        raise_not_found("Product")
    if payload.id and payload.id != entity_id:
        raise_bad_request("Product id cannot change")

    validate_product_references(payload, store)
    current = _parse_product(existing)
    payload = preserve_rich_content(payload, current)
    metadata = Metadata(version=current.metadata.version + 1, last_updated=datetime.now(timezone.utc))
    product = Product(
        id=entity_id,
        name=payload.name.strip(),
        category_id=payload.category_id.strip(),
        brand=clean_optional_text(payload.brand),
        npn=clean_optional_text(payload.npn),
        content_html=clean_optional_text(payload.content_html),
        content_text=clean_optional_text(payload.content_text),
        content_json=payload.content_json,
        image_urls=clean_text_list(payload.image_urls),
        formulation=_clean_formulation(payload.formulation),
        warnings=clean_text_list(payload.warnings),
        recommended_dosage=clean_optional_text(payload.recommended_dosage),
        duration_of_use=clean_optional_text(payload.duration_of_use),
        directions=clean_optional_text(payload.directions),
        flags=payload.flags or current.flags,
        metadata=metadata,
    )
    store.update_entity("products", entity_id, product.model_dump(mode="json"))
    return product


@router.delete("/{entity_id}", response_model=DeleteResult)
def delete_product(entity_id: str) -> DeleteResult:
    existing = store.read_entity("products", entity_id)
    if existing is None:
        raise_not_found("Product")
    references = cleanup_product_references(entity_id, store)
    store.delete_entity("products", entity_id)
    return build_delete_result("Product", references)
