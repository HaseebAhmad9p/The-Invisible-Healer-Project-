from __future__ import annotations

import re
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from ...orchestrator import get_orchestrator

router = APIRouter(prefix="/docs", tags=["docs"])


class DocChunk(BaseModel):
    path: str
    entity_type: str
    entity_id: str
    chunk_type: str
    title: Optional[str] = None
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    content_json: Optional[dict[str, Any]] = None
    meta: dict[str, Any] = Field(default_factory=dict)


def _normalize_path(value: str) -> str:
    cleaned = (value or "").strip().replace("\\", "/")
    cleaned = re.sub(r"/+", "/", cleaned)
    return cleaned.strip("/")


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (value or "").strip().lower())
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug


def _strip_html(html: str) -> str:
    if not html:
        return ""
    text = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", text).strip()


def _resolve_doc_text(content_text: Optional[str], content_html: Optional[str]) -> Optional[str]:
    if content_text and content_text.strip():
        return content_text.strip()
    if content_html and content_html.strip():
        return _strip_html(content_html)
    return None


def _entity_content(path: str, entity_type: str, entity_id: str, entity: dict) -> DocChunk:
    content_html = entity.get("content_html")
    content_text = _resolve_doc_text(entity.get("content_text"), content_html)
    return DocChunk(
        path=path,
        entity_type=entity_type,
        entity_id=entity_id,
        chunk_type="entity_content",
        title=entity.get("name") or entity.get("title") or entity_id,
        content_html=content_html,
        content_text=content_text,
        content_json=entity.get("content_json"),
        meta={},
    )


def _find_by_id(items: list[dict], key: str, value: str) -> Optional[dict]:
    for item in items:
        if item.get(key) == value:
            return item
    return None


def _match_ingredient(chunks: list[dict], ingredient_slug: str) -> Optional[dict]:
    for item in chunks:
        name = item.get("ingredient") or ""
        if _slugify(name) == ingredient_slug:
            return item
    return None


def _resolve_doc_path(path: str) -> Optional[DocChunk]:
    cleaned = _normalize_path(path)
    if not cleaned:
        return None

    parts = cleaned.split("/")
    if not parts:
        return None

    root = parts[0]
    if len(parts) < 2:
        return None

    orch = get_orchestrator()

    entity_roots = {
        "health_issues",
        "symptoms",
        "products",
        "remedies",
        "categories",
        "foods",
        "red_flags",
        "blog_posts",
    }

    if root in entity_roots and (len(parts) == 2 or (len(parts) == 3 and parts[2] == "content")):
        entity_id = parts[1]
        entity = orch.get_by_id(root, entity_id)
        if not entity:
            return None
        return _entity_content(cleaned, root, entity_id, entity)

    if root == "health_issues":
        issue_id = parts[1]
        issue = orch.get_by_id("health_issues", issue_id)
        if not issue:
            return None

        if len(parts) == 3 and parts[2] == "category_doc":
            content_html = issue.get("category_doc_html")
            content_text = _resolve_doc_text(issue.get("category_doc_text"), content_html)
            return DocChunk(
                path=cleaned,
                entity_type="health_issues",
                entity_id=issue_id,
                chunk_type="category_doc",
                title=f"Category doc ({issue_id})",
                content_html=content_html,
                content_text=content_text,
                content_json=None,
                meta={},
            )

        if len(parts) >= 3 and parts[2] == "baseline_products":
            if len(parts) == 4:
                product_id = parts[3]
                docs = issue.get("baseline_product_docs") or []
                doc = _find_by_id(docs, "product_id", product_id)
                if not doc:
                    return None
                ingredient_chunks = doc.get("ingredient_chunks") or []
                ingredient_slugs = [
                    _slugify(chunk.get("ingredient") or "")
                    for chunk in ingredient_chunks
                    if (chunk.get("ingredient") or "").strip()
                ]
                content_html = doc.get("doc_html")
                content_text = _resolve_doc_text(doc.get("doc_text"), content_html)
                return DocChunk(
                    path=cleaned,
                    entity_type="health_issues",
                    entity_id=issue_id,
                    chunk_type="baseline_product_doc",
                    title=f"Baseline product doc ({product_id})",
                    content_html=content_html,
                    content_text=content_text,
                    content_json=None,
                    meta={
                        "product_id": product_id,
                        "dosage": doc.get("dosage"),
                        "ingredient_slugs": ingredient_slugs,
                    },
                )
            if len(parts) == 6 and parts[4] == "ingredients":
                product_id = parts[3]
                ingredient_slug = parts[5]
                docs = issue.get("baseline_product_docs") or []
                doc = _find_by_id(docs, "product_id", product_id)
                if not doc:
                    return None
                ingredient_chunks = doc.get("ingredient_chunks") or []
                ingredient_doc = _match_ingredient(ingredient_chunks, ingredient_slug)
                if not ingredient_doc:
                    return None
                content_html = ingredient_doc.get("doc_html")
                content_text = _resolve_doc_text(ingredient_doc.get("doc_text"), content_html)
                return DocChunk(
                    path=cleaned,
                    entity_type="health_issues",
                    entity_id=issue_id,
                    chunk_type="baseline_product_ingredient",
                    title=f"Ingredient doc ({product_id})",
                    content_html=content_html,
                    content_text=content_text,
                    content_json=None,
                    meta={
                        "product_id": product_id,
                        "ingredient": ingredient_doc.get("ingredient"),
                        "amount": ingredient_doc.get("amount"),
                    },
                )

        if len(parts) == 4 and parts[2] == "baseline_remedies":
            remedy_id = parts[3]
            docs = issue.get("baseline_remedy_docs") or []
            doc = _find_by_id(docs, "remedy_id", remedy_id)
            if not doc:
                return None
            content_html = doc.get("doc_html")
            content_text = _resolve_doc_text(doc.get("doc_text"), content_html)
            return DocChunk(
                path=cleaned,
                entity_type="health_issues",
                entity_id=issue_id,
                chunk_type="baseline_remedy_doc",
                title=f"Baseline remedy doc ({remedy_id})",
                content_html=content_html,
                content_text=content_text,
                content_json=None,
                meta={"remedy_id": remedy_id},
            )

        if len(parts) >= 3 and parts[2] == "symptoms":
            if len(parts) == 4:
                symptom_id = parts[3]
                links = orch.get_dataset("disease_symptoms")
                link = None
                for item in links:
                    if item.get("disease_id") == issue_id and item.get("symptom_id") == symptom_id:
                        link = item
                        break
                if not link:
                    return None
                content_html = link.get("doc_hi_sym_html")
                content_text = _resolve_doc_text(link.get("doc_hi_sym_text"), content_html)
                return DocChunk(
                    path=cleaned,
                    entity_type="health_issues",
                    entity_id=issue_id,
                    chunk_type="health_issue_symptom_doc",
                    title=f"Symptom doc ({symptom_id})",
                    content_html=content_html,
                    content_text=content_text,
                    content_json=None,
                    meta={
                        "symptom_id": symptom_id,
                        "weight": link.get("weight"),
                        "is_hallmark": link.get("is_hallmark"),
                        "typical": link.get("typical"),
                    },
                )
            if len(parts) == 8 and parts[4] == "products" and parts[6] == "ingredients":
                symptom_id = parts[3]
                product_id = parts[5]
                ingredient_slug = parts[7]
                links = orch.get_dataset("disease_symptoms")
                link = None
                for item in links:
                    if item.get("disease_id") == issue_id and item.get("symptom_id") == symptom_id:
                        link = item
                        break
                if not link:
                    return None
                product_chunks = link.get("doc_ingredient_chunks") or []
                product_doc = _find_by_id(product_chunks, "product_id", product_id)
                if not product_doc:
                    return None
                ingredient_doc = _match_ingredient(product_doc.get("ingredients") or [], ingredient_slug)
                if not ingredient_doc:
                    return None
                content_html = ingredient_doc.get("doc_html")
                content_text = _resolve_doc_text(ingredient_doc.get("doc_text"), content_html)
                return DocChunk(
                    path=cleaned,
                    entity_type="health_issues",
                    entity_id=issue_id,
                    chunk_type="health_issue_symptom_ingredient",
                    title=f"HI symptom ingredient doc ({product_id})",
                    content_html=content_html,
                    content_text=content_text,
                    content_json=None,
                    meta={
                        "symptom_id": symptom_id,
                        "product_id": product_id,
                        "ingredient": ingredient_doc.get("ingredient"),
                        "amount": ingredient_doc.get("amount"),
                    },
                )

        if len(parts) == 4 and parts[2] == "foods":
            food_id = parts[3]
            links = orch.get_dataset("health_issue_foods")
            link = None
            for item in links:
                if item.get("health_issue_id") == issue_id and item.get("food_id") == food_id:
                    link = item
                    break
            if not link:
                return None
            content_html = link.get("doc_html")
            content_text = _resolve_doc_text(link.get("doc_text"), content_html)
            return DocChunk(
                path=cleaned,
                entity_type="health_issues",
                entity_id=issue_id,
                chunk_type="health_issue_food_doc",
                title=f"Food doc ({food_id})",
                content_html=content_html,
                content_text=content_text,
                content_json=None,
                meta={
                    "food_id": food_id,
                    "relationship_type": link.get("relationship_type"),
                    "priority": link.get("priority"),
                    "reason": link.get("reason"),
                    "notes": link.get("notes"),
                },
            )

    if root == "symptoms":
        symptom_id = parts[1]
        symptom = orch.get_by_id("symptoms", symptom_id)
        if not symptom:
            return None

        if len(parts) >= 3 and parts[2] == "products":
            if len(parts) == 4:
                product_id = parts[3]
                links = symptom.get("linked_products") or []
                link = _find_by_id(links, "product_id", product_id)
                if not link:
                    return None
                ingredient_docs = link.get("ingredient_docs") or []
                ingredient_slugs = [
                    _slugify(chunk.get("ingredient") or "")
                    for chunk in ingredient_docs
                    if (chunk.get("ingredient") or "").strip()
                ]
                content_html = link.get("doc_html")
                content_text = _resolve_doc_text(link.get("doc_text"), content_html)
                return DocChunk(
                    path=cleaned,
                    entity_type="symptoms",
                    entity_id=symptom_id,
                    chunk_type="symptom_product_doc",
                    title=f"Symptom product doc ({product_id})",
                    content_html=content_html,
                    content_text=content_text,
                    content_json=None,
                    meta={
                        "product_id": product_id,
                        "priority": link.get("priority"),
                        "notes": link.get("notes"),
                        "dosage": link.get("dosage"),
                        "ingredient_slugs": ingredient_slugs,
                    },
                )
            if len(parts) == 6 and parts[4] == "ingredients":
                product_id = parts[3]
                ingredient_slug = parts[5]
                links = symptom.get("linked_products") or []
                link = _find_by_id(links, "product_id", product_id)
                if not link:
                    return None
                ingredient_doc = _match_ingredient(link.get("ingredient_docs") or [], ingredient_slug)
                if not ingredient_doc:
                    return None
                content_html = ingredient_doc.get("doc_html")
                content_text = _resolve_doc_text(ingredient_doc.get("doc_text"), content_html)
                return DocChunk(
                    path=cleaned,
                    entity_type="symptoms",
                    entity_id=symptom_id,
                    chunk_type="symptom_product_ingredient",
                    title=f"Symptom product ingredient ({product_id})",
                    content_html=content_html,
                    content_text=content_text,
                    content_json=None,
                    meta={
                        "product_id": product_id,
                        "ingredient": ingredient_doc.get("ingredient"),
                        "amount": ingredient_doc.get("amount"),
                    },
                )

        if len(parts) == 4 and parts[2] == "remedies":
            remedy_id = parts[3]
            links = symptom.get("linked_remedies") or []
            link = _find_by_id(links, "remedy_id", remedy_id)
            if not link:
                return None
            content_html = link.get("doc_html")
            content_text = _resolve_doc_text(link.get("doc_text"), content_html)
            return DocChunk(
                path=cleaned,
                entity_type="symptoms",
                entity_id=symptom_id,
                chunk_type="symptom_remedy_doc",
                title=f"Symptom remedy doc ({remedy_id})",
                content_html=content_html,
                content_text=content_text,
                content_json=None,
                meta={
                    "remedy_id": remedy_id,
                    "priority": link.get("priority"),
                    "notes": link.get("notes"),
                },
            )

    return None


@router.get("/resolve", response_model=DocChunk)
def resolve_doc(
    path: Optional[str] = Query(None, description="Doc path to resolve"),
    doc_id: Optional[str] = Query(None, description="Alias for path"),
) -> DocChunk:
    target = path or doc_id or ""
    doc = _resolve_doc_path(target)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document path not found")
    return doc


@router.get("/{doc_path:path}", response_model=DocChunk)
def get_doc_by_path(doc_path: str) -> DocChunk:
    doc = _resolve_doc_path(doc_path)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document path not found")
    return doc
