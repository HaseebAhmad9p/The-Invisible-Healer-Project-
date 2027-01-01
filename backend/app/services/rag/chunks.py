from __future__ import annotations

import hashlib
import json
import os
import unicodedata
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import Any, Iterable

from ...orchestrator import get_orchestrator

DEFAULT_CHILD_CHUNK_MAX_CHARS = 1400
DEFAULT_CHILD_CHUNK_OVERLAP_CHARS = 180
DEFAULT_CHILD_CHUNK_MIN_CHARS = 520


@dataclass(frozen=True, slots=True)
class RagChunk:
    source_path: str
    source_type: str
    source_id: str
    chunk_type: str
    title: str
    content: str
    metadata: dict[str, Any]
    relation_type: str | None = None
    visibility: str = "public"
    parent_source_path: str | None = None
    chunk_index: int = 0
    chunk_strategy: str = "admin_atomic_parent"
    token_estimate: int = 0

    @property
    def content_hash(self) -> str:
        payload = {
            "source_path": self.source_path,
            "title": self.title,
            "content": self.content,
            "metadata": self.metadata,
            "relation_type": self.relation_type,
            "visibility": self.visibility,
            "parent_source_path": self.parent_source_path,
            "chunk_index": self.chunk_index,
            "chunk_strategy": self.chunk_strategy,
        }
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def embedding_input(self, max_chars: int = 20000) -> str:
        text = (
            f"Title: {self.title}\n"
            f"Source type: {self.source_type}\n"
            f"Chunk type: {self.chunk_type}\n"
            f"Relation type: {self.relation_type or ''}\n\n"
            f"Chunk strategy: {self.chunk_strategy}\n\n"
            f"{self.content}"
        ).strip()
        if max_chars > 0 and len(text) > max_chars:
            return text[:max_chars].rsplit(" ", 1)[0].strip()
        return text

    def to_row(self) -> dict[str, Any]:
        return {
            "source_path": self.source_path,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "chunk_type": self.chunk_type,
            "relation_type": self.relation_type,
            "title": self.title,
            "content": self.content,
            "content_hash": self.content_hash,
            "metadata": self.metadata,
            "visibility": self.visibility,
            "parent_source_path": self.parent_source_path,
            "chunk_index": self.chunk_index,
            "chunk_strategy": self.chunk_strategy,
            "token_estimate": self.token_estimate or _estimate_tokens(self.content),
        }


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _clean_multiline_text(value: object) -> str:
    if value is None:
        return ""
    lines = [" ".join(line.split()) for line in str(value).splitlines()]
    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines:
        if line:
            current.append(line)
            continue
        if current:
            paragraphs.append(" ".join(current).strip())
            current = []
    if current:
        paragraphs.append(" ".join(current).strip())
    return "\n\n".join(part for part in paragraphs if part)


class _TextHTMLParser(HTMLParser):
    _BLOCK_TAGS = {"br", "p", "div", "li", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in self._BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self._BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if data:
            self.parts.append(data)

    def text(self) -> str:
        return _clean_multiline_text("".join(self.parts))


def _strip_html(html: object) -> str:
    text = str(html or "").strip()
    if not text:
        return ""
    parser = _TextHTMLParser()
    parser.feed(text)
    parser.close()
    return parser.text()


def _slugify(value: object) -> str:
    normalized = unicodedata.normalize("NFKD", _clean_text(value).lower())
    chars: list[str] = []
    previous_dash = False
    for char in normalized:
        if char.isascii() and char.isalnum():
            chars.append(char)
            previous_dash = False
        elif not previous_dash:
            chars.append("-")
            previous_dash = True
    return "".join(chars).strip("-")


def _json_to_text(value: object) -> str:
    if not value:
        return ""
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    except TypeError:
        return _clean_text(value)


def _content_from_fields(*values: object) -> str:
    parts: list[str] = []
    for value in values:
        if isinstance(value, dict):
            text = _json_to_text(value)
        elif isinstance(value, list):
            text = "\n".join(_clean_text(item) if not isinstance(item, dict) else _json_to_text(item) for item in value)
        else:
            raw = _clean_multiline_text(value)
            text = _strip_html(raw) if "<" in raw and ">" in raw else raw
        if text:
            parts.append(text)
    return "\n\n".join(parts).strip()


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int, *, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        value = default
    return max(minimum, min(value, maximum))


def _estimate_tokens(text: str) -> int:
    # Cheap approximation used for retrieval budgeting, not billing.
    return max(1, len(_clean_text(text)) // 4)


def _split_sentences(text: str) -> list[str]:
    sentences: list[str] = []
    start = 0
    for index, char in enumerate(text):
        if char not in {".", "?", "!", "؛", "۔"}:
            continue
        end = index + 1
        sentence = _clean_text(text[start:end])
        if sentence:
            sentences.append(sentence)
        start = end
    tail = _clean_text(text[start:])
    if tail:
        sentences.append(tail)
    return sentences or [_clean_text(text)]


def _paragraphs_for_child_chunks(content: str) -> list[str]:
    paragraphs = [_clean_text(part) for part in content.split("\n\n")]
    out: list[str] = []
    for paragraph in paragraphs:
        if not paragraph:
            continue
        if len(paragraph) <= _env_int("RAG_CHILD_CHUNK_MAX_CHARS", DEFAULT_CHILD_CHUNK_MAX_CHARS, minimum=600, maximum=4000):
            out.append(paragraph)
            continue
        out.extend(_split_sentences(paragraph))
    return out


def _child_chunks_for_content(content: str) -> list[str]:
    max_chars = _env_int("RAG_CHILD_CHUNK_MAX_CHARS", DEFAULT_CHILD_CHUNK_MAX_CHARS, minimum=600, maximum=4000)
    min_chars = _env_int("RAG_CHILD_CHUNK_MIN_CHARS", DEFAULT_CHILD_CHUNK_MIN_CHARS, minimum=150, maximum=max_chars)
    overlap_chars = _env_int("RAG_CHILD_CHUNK_OVERLAP_CHARS", DEFAULT_CHILD_CHUNK_OVERLAP_CHARS, minimum=0, maximum=max_chars // 2)

    if len(content) <= max_chars + overlap_chars:
        return []

    # Advance from the actual cut position so boundary words and short tails
    # are retained, even when a document contains one very long paragraph.
    remaining = content.strip()
    chunks: list[str] = []
    while len(remaining) > max_chars:
        cut = remaining.rfind("\n\n", min_chars, max_chars)
        if cut < min_chars:
            cut = remaining.rfind(" ", min_chars, max_chars)
        if cut < min_chars:
            cut = max_chars
        chunks.append(_clean_multiline_text(remaining[:cut]))
        remaining = remaining[max(1, cut - overlap_chars):].strip()
    if remaining:
        chunks.append(_clean_multiline_text(remaining))
    return chunks


def _entity_title(entity: dict, fallback: str) -> str:
    return (
        _clean_text(entity.get("name"))
        or _clean_text(entity.get("title"))
        or _clean_text(entity.get("display_name"))
        or _clean_text(entity.get("full_name"))
        or fallback
    )


def _visible_entity(entity: dict) -> bool:
    status = _clean_text(entity.get("status")).lower()
    return status not in {"draft", "deprecated", "inactive", "hidden"}


def _add_chunk(
    chunks: list[RagChunk],
    *,
    source_path: str,
    source_type: str,
    source_id: str,
    chunk_type: str,
    title: str,
    content: str,
    metadata: dict[str, Any] | None = None,
    relation_type: str | None = None,
    visibility: str = "public",
) -> None:
    cleaned = _content_from_fields(content)
    if not cleaned:
        return
    base_metadata = {
        **(metadata or {}),
        "chunk_level": "parent",
        "chunk_strategy": "admin_atomic_parent",
    }
    cleaned_title = _clean_text(title) or source_path
    parent_chunk = RagChunk(
        source_path=source_path,
        source_type=source_type,
        source_id=source_id,
        chunk_type=chunk_type,
        relation_type=relation_type,
        title=cleaned_title,
        content=cleaned,
        metadata=base_metadata,
        visibility=visibility,
        chunk_strategy="admin_atomic_parent",
        token_estimate=_estimate_tokens(cleaned),
    )
    chunks.append(parent_chunk)

    if not _env_bool("RAG_ENABLE_CHILD_CHUNKS", True):
        return

    child_parts = _child_chunks_for_content(cleaned)
    for index, child_content in enumerate(child_parts, 1):
        child_metadata = {
            **(metadata or {}),
            "chunk_level": "child",
            "chunk_strategy": "document_specific_parent_child",
            "parent_source_path": source_path,
            "chunk_index": index,
            "parent_title": cleaned_title,
        }
        chunks.append(
            RagChunk(
                source_path=f"{source_path}/parts/{index:03d}",
                source_type=source_type,
                source_id=source_id,
                chunk_type=chunk_type,
                relation_type=relation_type,
                title=f"{cleaned_title} part {index}",
                content=child_content,
                metadata=child_metadata,
                visibility=visibility,
                parent_source_path=source_path,
                chunk_index=index,
                chunk_strategy="document_specific_parent_child",
                token_estimate=_estimate_tokens(child_content),
            )
        )


def _find_by_id(items: Iterable[dict], key: str, value: str) -> dict | None:
    for item in items:
        if _clean_text(item.get(key)) == value:
            return item
    return None


def _index_entity_content(chunks: list[RagChunk], dataset_name: str, entity: dict, *, fallback_fields: list[str]) -> None:
    entity_id = _clean_text(entity.get("id"))
    if not entity_id or not _visible_entity(entity):
        return
    title = _entity_title(entity, entity_id)
    fallback_values = [entity.get(field) for field in fallback_fields]
    imported = entity.get("content_json") or {}
    documents = imported.get("documents") if isinstance(imported, dict) else None
    if documents:
        for doc in documents:
            for index, section in enumerate(doc.get("sections") or [{"title": doc["title"], "text": doc["text"]}], 1):
                _add_chunk(
                    chunks,
                    source_path=f"{dataset_name}/{entity_id}/documents/{_slugify(doc['source_file'])}/{index:03d}",
                    source_type=dataset_name, source_id=entity_id, chunk_type="entity_content",
                    title=f"{title}: {section['title']}", content=section["text"],
                    metadata={"entity_name": title, "source_file": doc["source_file"], "document_sha256": doc["sha256"],
                              "section": section["title"], "imported_source": True},
                )
        return
    content = _content_from_fields(entity.get("content_text"), entity.get("content_html"), entity.get("content_json"), *fallback_values)
    _add_chunk(
        chunks,
        source_path=f"{dataset_name}/{entity_id}/content",
        source_type=dataset_name,
        source_id=entity_id,
        chunk_type="entity_content",
        title=title,
        content=content,
        metadata={"entity_name": title},
    )


def _index_health_issue_chunks(chunks: list[RagChunk], health_issue: dict) -> None:
    issue_id = _clean_text(health_issue.get("id"))
    if not issue_id or not _visible_entity(health_issue):
        return
    issue_name = _entity_title(health_issue, issue_id)

    _add_chunk(
        chunks,
        source_path=f"health_issues/{issue_id}/category_doc",
        source_type="health_issues",
        source_id=issue_id,
        chunk_type="category_doc",
        title=f"{issue_name} category documentation",
        content=_content_from_fields(health_issue.get("category_doc_text"), health_issue.get("category_doc_html")),
        metadata={"health_issue_id": issue_id, "health_issue_name": issue_name},
    )

    for doc in health_issue.get("baseline_product_docs") or []:
        if not isinstance(doc, dict):
            continue
        product_id = _clean_text(doc.get("product_id"))
        if not product_id:
            continue
        _add_chunk(
            chunks,
            source_path=f"health_issues/{issue_id}/baseline_products/{product_id}",
            source_type="health_issues",
            source_id=issue_id,
            chunk_type="baseline_product_doc",
            relation_type="health_issue_product",
            title=f"{issue_name} baseline product documentation",
            content=_content_from_fields(doc.get("doc_text"), doc.get("doc_html"), doc.get("dosage")),
            metadata={"health_issue_id": issue_id, "health_issue_name": issue_name, "product_id": product_id, "dosage": doc.get("dosage")},
        )
        for ingredient_doc in doc.get("ingredient_chunks") or []:
            if not isinstance(ingredient_doc, dict):
                continue
            ingredient = _clean_text(ingredient_doc.get("ingredient"))
            ingredient_slug = _slugify(ingredient)
            if not ingredient_slug:
                continue
            _add_chunk(
                chunks,
                source_path=f"health_issues/{issue_id}/baseline_products/{product_id}/ingredients/{ingredient_slug}",
                source_type="health_issues",
                source_id=issue_id,
                chunk_type="baseline_product_ingredient",
                relation_type="health_issue_product_ingredient",
                title=f"{issue_name} product ingredient: {ingredient}",
                content=_content_from_fields(ingredient_doc.get("doc_text"), ingredient_doc.get("doc_html"), ingredient_doc.get("amount")),
                metadata={
                    "health_issue_id": issue_id,
                    "health_issue_name": issue_name,
                    "product_id": product_id,
                    "ingredient": ingredient,
                    "amount": ingredient_doc.get("amount"),
                },
            )

    for doc in health_issue.get("baseline_remedy_docs") or []:
        if not isinstance(doc, dict):
            continue
        remedy_id = _clean_text(doc.get("remedy_id"))
        if not remedy_id:
            continue
        _add_chunk(
            chunks,
            source_path=f"health_issues/{issue_id}/baseline_remedies/{remedy_id}",
            source_type="health_issues",
            source_id=issue_id,
            chunk_type="baseline_remedy_doc",
            relation_type="health_issue_remedy",
            title=f"{issue_name} baseline remedy documentation",
            content=_content_from_fields(doc.get("doc_text"), doc.get("doc_html")),
            metadata={"health_issue_id": issue_id, "health_issue_name": issue_name, "remedy_id": remedy_id},
        )


def _index_disease_symptom_chunks(chunks: list[RagChunk], links: list[dict]) -> None:
    for link in links:
        issue_id = _clean_text(link.get("disease_id"))
        symptom_id = _clean_text(link.get("symptom_id"))
        if not issue_id or not symptom_id:
            continue
        base_meta = {
            "health_issue_id": issue_id,
            "symptom_id": symptom_id,
            "weight": link.get("weight"),
            "is_hallmark": link.get("is_hallmark"),
            "typical": link.get("typical"),
        }
        _add_chunk(
            chunks,
            source_path=f"health_issues/{issue_id}/symptoms/{symptom_id}",
            source_type="health_issues",
            source_id=issue_id,
            chunk_type="health_issue_symptom_doc",
            relation_type="health_issue_symptom",
            title=f"Health issue symptom documentation: {issue_id} / {symptom_id}",
            content=_content_from_fields(link.get("doc_hi_sym_text"), link.get("doc_hi_sym_html")),
            metadata=base_meta,
        )

        for product_doc in link.get("doc_ingredient_chunks") or []:
            if not isinstance(product_doc, dict):
                continue
            product_id = _clean_text(product_doc.get("product_id"))
            if not product_id:
                continue
            for ingredient_doc in product_doc.get("ingredients") or []:
                if not isinstance(ingredient_doc, dict):
                    continue
                ingredient = _clean_text(ingredient_doc.get("ingredient"))
                ingredient_slug = _slugify(ingredient)
                if not ingredient_slug:
                    continue
                _add_chunk(
                    chunks,
                    source_path=f"health_issues/{issue_id}/symptoms/{symptom_id}/products/{product_id}/ingredients/{ingredient_slug}",
                    source_type="health_issues",
                    source_id=issue_id,
                    chunk_type="health_issue_symptom_ingredient",
                    relation_type="health_issue_symptom_product_ingredient",
                    title=f"Health issue symptom ingredient documentation: {ingredient}",
                    content=_content_from_fields(ingredient_doc.get("doc_text"), ingredient_doc.get("doc_html"), ingredient_doc.get("amount")),
                    metadata={**base_meta, "product_id": product_id, "ingredient": ingredient, "amount": ingredient_doc.get("amount")},
                )

        for remedy_doc in link.get("doc_remedy_chunks") or []:
            if not isinstance(remedy_doc, dict):
                continue
            remedy_id = _clean_text(remedy_doc.get("remedy_id"))
            if not remedy_id:
                continue
            _add_chunk(
                chunks,
                source_path=f"health_issues/{issue_id}/symptoms/{symptom_id}/remedies/{remedy_id}",
                source_type="health_issues",
                source_id=issue_id,
                chunk_type="health_issue_symptom_remedy_doc",
                relation_type="health_issue_symptom_remedy",
                title=f"Health issue symptom remedy documentation: {remedy_id}",
                content=_content_from_fields(remedy_doc.get("doc_text"), remedy_doc.get("doc_html")),
                metadata={**base_meta, "remedy_id": remedy_id},
            )


def _index_health_issue_food_chunks(chunks: list[RagChunk], links: list[dict]) -> None:
    for link in links:
        issue_id = _clean_text(link.get("health_issue_id"))
        food_id = _clean_text(link.get("food_id"))
        if not issue_id or not food_id:
            continue
        relationship_type = _clean_text(link.get("relationship_type"))
        _add_chunk(
            chunks,
            source_path=f"health_issues/{issue_id}/foods/{food_id}",
            source_type="health_issues",
            source_id=issue_id,
            chunk_type="health_issue_food_doc",
            relation_type=f"health_issue_food_{relationship_type}" if relationship_type else "health_issue_food",
            title=f"Health issue food documentation: {issue_id} / {food_id}",
            content=_content_from_fields(link.get("doc_text"), link.get("doc_html"), link.get("reason"), link.get("notes")),
            metadata={
                "health_issue_id": issue_id,
                "food_id": food_id,
                "relationship_type": relationship_type,
                "priority": link.get("priority"),
                "reason": link.get("reason"),
                "notes": link.get("notes"),
            },
        )


def _index_symptom_relationship_chunks(chunks: list[RagChunk], symptom: dict) -> None:
    symptom_id = _clean_text(symptom.get("id"))
    if not symptom_id or not _visible_entity(symptom):
        return
    symptom_name = _entity_title(symptom, symptom_id)

    for link in symptom.get("linked_products") or []:
        if not isinstance(link, dict):
            continue
        product_id = _clean_text(link.get("product_id"))
        if not product_id:
            continue
        _add_chunk(
            chunks,
            source_path=f"symptoms/{symptom_id}/products/{product_id}",
            source_type="symptoms",
            source_id=symptom_id,
            chunk_type="symptom_product_doc",
            relation_type="symptom_product",
            title=f"{symptom_name} product documentation",
            content=_content_from_fields(link.get("doc_text"), link.get("doc_html"), link.get("notes"), link.get("dosage")),
            metadata={"symptom_id": symptom_id, "symptom_name": symptom_name, "product_id": product_id, "priority": link.get("priority"), "dosage": link.get("dosage")},
        )
        for ingredient_doc in link.get("ingredient_docs") or []:
            if not isinstance(ingredient_doc, dict):
                continue
            ingredient = _clean_text(ingredient_doc.get("ingredient"))
            ingredient_slug = _slugify(ingredient)
            if not ingredient_slug:
                continue
            _add_chunk(
                chunks,
                source_path=f"symptoms/{symptom_id}/products/{product_id}/ingredients/{ingredient_slug}",
                source_type="symptoms",
                source_id=symptom_id,
                chunk_type="symptom_product_ingredient",
                relation_type="symptom_product_ingredient",
                title=f"{symptom_name} product ingredient: {ingredient}",
                content=_content_from_fields(ingredient_doc.get("doc_text"), ingredient_doc.get("doc_html"), ingredient_doc.get("amount")),
                metadata={"symptom_id": symptom_id, "symptom_name": symptom_name, "product_id": product_id, "ingredient": ingredient, "amount": ingredient_doc.get("amount")},
            )

    for link in symptom.get("linked_remedies") or []:
        if not isinstance(link, dict):
            continue
        remedy_id = _clean_text(link.get("remedy_id"))
        if not remedy_id:
            continue
        _add_chunk(
            chunks,
            source_path=f"symptoms/{symptom_id}/remedies/{remedy_id}",
            source_type="symptoms",
            source_id=symptom_id,
            chunk_type="symptom_remedy_doc",
            relation_type="symptom_remedy",
            title=f"{symptom_name} remedy documentation",
            content=_content_from_fields(link.get("doc_text"), link.get("doc_html"), link.get("notes")),
            metadata={"symptom_id": symptom_id, "symptom_name": symptom_name, "remedy_id": remedy_id, "priority": link.get("priority")},
        )


def build_existing_admin_chunks() -> list[RagChunk]:
    orch = get_orchestrator()
    chunks: list[RagChunk] = []

    for issue in orch.get_dataset("health_issues"):
        _index_entity_content(chunks, "health_issues", issue, fallback_fields=["overview"])
        _index_health_issue_chunks(chunks, issue)

    for symptom in orch.get_dataset("symptoms"):
        _index_entity_content(chunks, "symptoms", symptom, fallback_fields=["overview"])
        _index_symptom_relationship_chunks(chunks, symptom)

    for product in orch.get_dataset("products"):
        _index_entity_content(
            chunks,
            "products",
            product,
            fallback_fields=["formulation", "warnings", "recommended_dosage", "duration_of_use", "directions"],
        )

    for remedy in orch.get_dataset("remedies"):
        _index_entity_content(chunks, "remedies", remedy, fallback_fields=["instructions", "dosage_amount", "duration", "warnings"])

    for food in orch.get_dataset("foods"):
        _index_entity_content(
            chunks,
            "foods",
            food,
            fallback_fields=["overview", "benefits", "risks", "preparation_tips", "serving_suggestions"],
        )

    for category in orch.get_dataset("categories"):
        _index_entity_content(chunks, "categories", category, fallback_fields=["description"])

    _index_disease_symptom_chunks(chunks, orch.get_dataset("disease_symptoms"))
    _index_health_issue_food_chunks(chunks, orch.get_dataset("health_issue_foods"))

    deduped: dict[str, RagChunk] = {}
    for chunk in chunks:
        deduped.setdefault(chunk.source_path, chunk)
    return list(deduped.values())
