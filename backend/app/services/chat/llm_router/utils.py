# backend/app/services/chat/llm_router/utils.py
"""
Utility functions for text processing and entity matching.
"""

import re
import html
from typing import Optional


_RE_NON_WORD = re.compile(r"[^a-z0-9\s]+")


def norm_text(value: str) -> str:
    """Normalize text for matching: lowercase, remove punctuation, collapse whitespace."""
    text = _RE_NON_WORD.sub(" ", (value or "").lower())
    return re.sub(r"\s+", " ", text).strip()


def find_best_name_match(text: str, names: list[str]) -> Optional[str]:
    """Find the best matching name from a list using containment and token overlap."""
    if not text or not names:
        return None

    text_norm = norm_text(text)
    if not text_norm:
        return None

    # Exact/containment match first.
    for raw_name in names:
        name = norm_text(raw_name or "")
        if name and (len(name) >= 3 or len(name.split()) > 1) and name in text_norm:
            return raw_name

    # Token-overlap fallback for names with punctuation/aliases.
    text_tokens = set(text_norm.split())
    best_name = None
    best_score = 0
    for raw_name in names:
        name_tokens = set(norm_text(raw_name or "").split())
        if not name_tokens:
            continue
        overlap = len(text_tokens & name_tokens)
        if overlap > best_score:
            best_score = overlap
            best_name = raw_name
    return best_name if best_score >= 2 else None


def find_item_by_name(name: str, items: list[dict]) -> Optional[dict]:
    """Find item by name (case-insensitive partial match)."""
    if not name or not items:
        return None
    name_lower = name.lower().strip()

    # First try exact match
    for item in items:
        item_name = (item.get("name") or "").lower()
        if item_name == name_lower:
            return item

    # Then try contains (item name contains query)
    for item in items:
        item_name = (item.get("name") or "").lower()
        if name_lower in item_name:
            return item

    # Then try reverse contains (query contains item name)
    for item in items:
        item_name = (item.get("name") or "").lower()
        if item_name and item_name in name_lower:
            return item

    # Try word-by-word matching for multi-word names
    name_words = set(name_lower.split())
    for item in items:
        item_name = (item.get("name") or "").lower()
        item_words = set(item_name.split())
        # Match if most words overlap
        overlap = len(name_words & item_words)
        if overlap >= min(2, len(item_words)):
            return item

    return None


def find_symptom_by_name(name: str, symptoms: list[dict]) -> Optional[dict]:
    """Find symptom by name/synonym/patient phrase."""
    if not name or not symptoms:
        return None
    name_norm = norm_text(name)
    if not name_norm:
        return None

    for symptom in symptoms:
        symptom_name = norm_text(symptom.get("name") or "")
        if symptom_name and (symptom_name == name_norm or symptom_name in name_norm or name_norm in symptom_name):
            return symptom
        for alt in (symptom.get("synonyms") or []) + (symptom.get("patient_phrases") or []):
            alt_norm = norm_text(alt)
            if alt_norm and (alt_norm == name_norm or alt_norm in name_norm or name_norm in alt_norm):
                return symptom
    return None


def clean_doc_text(value: str) -> str:
    """Clean HTML and normalize whitespace in document text."""
    if not value:
        return ""
    text = html.unescape(str(value)).replace("\xa0", " ")
    text = re.sub(r"(?i)<\s*br\s*/?\s*>", "\n", text)
    text = re.sub(r"(?i)</\s*p\s*>", "\n\n", text)
    text = re.sub(r"(?i)<\s*li[^>]*>", "• ", text)
    text = re.sub(r"(?i)</\s*li\s*>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return "\n\n".join(part.strip() for part in text.split("\n\n") if part.strip()).strip()


def has_meaningful_text(value: str) -> bool:
    """Check if text has meaningful content (at least 10 chars after cleaning)."""
    cleaned = clean_doc_text(value)
    return bool(cleaned and len(cleaned) >= 10)


def summarize_text(value: str, max_chars: int = 520, max_sentences: int = 4) -> str:
    """Summarize text to a maximum number of characters and sentences."""
    cleaned = clean_doc_text(value)
    if not cleaned:
        return ""

    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    picked: list[str] = []
    total = 0
    for sentence in sentences:
        if not sentence:
            continue
        sentence = sentence.strip()
        if not sentence:
            continue
        if picked and (len(picked) >= max_sentences or total + len(sentence) > max_chars):
            break
        picked.append(sentence)
        total += len(sentence)

    summary = " ".join(picked).strip() if picked else cleaned.strip()
    if len(summary) > max_chars:
        summary = summary[: max_chars - 3].rstrip() + "..."
    return summary
