"""
Follow-up documentation resolver.

Provides targeted answers using basic fields + documentation text.
"""
from __future__ import annotations

from html.parser import HTMLParser
from typing import Iterable


_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "than", "to", "of", "in", "on", "for", "with",
    "about", "what", "why", "how", "when", "where", "which", "is", "are", "was", "were", "be", "been",
    "this", "that", "these", "those", "it", "its", "my", "your", "their", "our", "you", "me",
}


def _norm(text: str) -> str:
    chars = [char if (char.isalnum() or char.isspace()) else " " for char in (text or "").strip().lower()]
    return " ".join("".join(chars).split())


class _TextHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data:
            self.parts.append(data)

    def text(self) -> str:
        return " ".join(" ".join(self.parts).split())


def _strip_html(html: str) -> str:
    if not html:
        return ""
    parser = _TextHTMLParser()
    parser.feed(html)
    parser.close()
    return parser.text()


def _get_doc_text(item: dict) -> str:
    if not item:
        return ""
    content_text = item.get("content_text") or ""
    if content_text.strip():
        return content_text.strip()
    content_html = item.get("content_html") or ""
    if content_html.strip():
        return _strip_html(content_html)
    return ""


def _question_keywords(user_message: str) -> list[str]:
    tokens = _norm(user_message).split()
    keywords = [t for t in tokens if t and t not in _STOPWORDS and len(t) > 2]
    return keywords[:12]


def extract_relevant_snippet(doc_text: str, user_message: str, max_sentences: int = 2) -> str:
    if not doc_text:
        return ""
    keywords = _question_keywords(user_message)
    if not keywords:
        return ""
    sentences: list[str] = []
    start = 0
    for index, char in enumerate(doc_text):
        if char not in {".", "!", "?"}:
            continue
        sentence = doc_text[start:index + 1].strip()
        if sentence:
            sentences.append(sentence)
        start = index + 1
    tail = doc_text[start:].strip()
    if tail:
        sentences.append(tail)
    scored: list[tuple[int, str]] = []
    for sentence in sentences:
        s_norm = _norm(sentence)
        score = sum(1 for k in keywords if k in s_norm)
        if score > 0:
            scored.append((score, sentence.strip()))
    if not scored:
        return ""
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [s for _, s in scored[:max_sentences] if s]
    return " ".join(top).strip()


def get_doc_snippet(item: dict, user_message: str) -> str:
    doc_text = _get_doc_text(item)
    return extract_relevant_snippet(doc_text, user_message)


def _match_name(user_text: str, name: str) -> bool:
    if not name:
        return False
    n = _norm(name)
    if len(n) < 3:
        return False
    return n in _norm(user_text)


def find_entity_mentions(
    user_message: str,
    items: list[dict],
    name_keys: Iterable[str] = ("name",),
    alias_keys: Iterable[str] = ("aliases", "synonyms"),
) -> list[dict]:
    matched = []
    for item in items:
        for key in name_keys:
            name = item.get(key)
            if isinstance(name, str) and _match_name(user_message, name):
                matched.append(item)
                break
        else:
            found_alias = False
            for key in alias_keys:
                aliases = item.get(key) or []
                if isinstance(aliases, list):
                    for alias in aliases:
                        if isinstance(alias, str) and _match_name(user_message, alias):
                            matched.append(item)
                            found_alias = True
                            break
                if found_alias:
                    break
    # De-dup by id
    seen = set()
    unique = []
    for item in matched:
        item_id = item.get("id")
        if item_id and item_id in seen:
            continue
        if item_id:
            seen.add(item_id)
        unique.append(item)
    return unique


def build_simple_entity_answer(entity_type: str, item: dict, user_message: str) -> str:
    name = item.get("name", "Unknown")
    item_id = item.get("id")
    link = ""
    if item_id:
        if entity_type == "health_issues":
            link = f"/health-issues/{item_id}"
        elif entity_type == "symptoms":
            link = f"/symptoms/{item_id}"
        elif entity_type == "foods":
            link = f"/foods/{item_id}"
        elif entity_type == "red_flags":
            link = f"/red-flags/{item_id}"
        elif entity_type == "products":
            link = f"/products/{item_id}"
        elif entity_type == "remedies":
            link = f"/remedies/{item_id}"

    parts = [f"{name} ({entity_type.replace('_', ' ')[:-1] if entity_type.endswith('s') else entity_type})"]

    if entity_type == "health_issues":
        overview = item.get("overview") or ""
        severity = item.get("severity_class") or ""
        if overview:
            parts.append(f"- Overview: {overview}")
        if severity:
            parts.append(f"- Severity: {severity.replace('_', ' ')}")
    elif entity_type == "symptoms":
        overview = item.get("overview") or ""
        category = item.get("category_name") or item.get("category_id") or ""
        user_context = item.get("user_context") or ""
        if overview:
            parts.append(f"- Overview: {overview}")
        if category:
            parts.append(f"- Category: {category}")
        if user_context:
            parts.append(f"- Your description: {user_context}")
    elif entity_type == "foods":
        benefits = item.get("benefits") or []
        risks = item.get("risks") or []
        if benefits:
            parts.append(f"- Benefits: {benefits[0]}")
        if risks:
            parts.append(f"- Risks: {risks[0]}")
    elif entity_type == "red_flags":
        urgency = item.get("urgency") or ""
        message = item.get("message") or ""
        if urgency:
            parts.append(f"- Urgency: {urgency}")
        if message:
            parts.append(f"- Warning: {message}")

    doc_snippet = get_doc_snippet(item, user_message)
    if doc_snippet:
        parts.append(f"- From documentation: {doc_snippet}")

    if link:
        parts.append(f"- Open in Library: [View profile]({link})")

    return "\n".join(parts).strip()
