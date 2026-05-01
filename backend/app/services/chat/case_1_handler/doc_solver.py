"""
doc_solver.py

Shared helpers to pick the best documentation text for LLM fallback.

Priority:
1) doc_text
2) doc_html (converted to text)
3) content_text
4) content_html (converted to text)
5) "" (no longform knowledge available)

Also includes:
- minimal HTML -> text conversion
- safe truncation for prompt size control
"""

from __future__ import annotations

from html.parser import HTMLParser
from typing import Optional


class _PromptHTMLParser(HTMLParser):
    _BLOCK_TAGS = {"br", "p", "div", "li", "h1", "h2", "h3"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_name = tag.lower()
        if tag_name in {"script", "style"}:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag_name in self._BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag_name = tag.lower()
        if tag_name in {"script", "style"} and self.skip_depth:
            self.skip_depth -= 1
            return
        if self.skip_depth:
            return
        if tag_name in self._BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip_depth and data:
            self.parts.append(data)

    def text(self) -> str:
        lines = [" ".join(line.split()) for line in "".join(self.parts).splitlines()]
        return "\n".join(line for line in lines if line).strip()


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def html_to_text(html: str) -> str:
    """Very small 'good enough' HTML -> text for prompts (no external deps)."""
    s = _clean_text(html)
    if not s:
        return ""
    parser = _PromptHTMLParser()
    parser.feed(s)
    parser.close()
    return parser.text()


def truncate_for_prompt(text: str, max_chars: int = 6000) -> str:
    t = _clean_text(text)
    if not t:
        return ""
    if len(t) <= max_chars:
        return t
    # keep head-heavy (usually most important)
    return t[: max_chars - 20].rstrip() + "\n\n[...truncated...]"


def pick_llm_knowledge_text(
    *,
    doc_text: Optional[str] = None,
    doc_html: Optional[str] = None,
    content_text: Optional[str] = None,
    content_html: Optional[str] = None,
    max_chars: int = 6000,
) -> str:
    """
    Returns the best available long-form knowledge text for LLM usage, in priority order.
    """
    dt = _clean_text(doc_text)
    if dt:
        return truncate_for_prompt(dt, max_chars=max_chars)

    dh = _clean_text(doc_html)
    if dh:
        return truncate_for_prompt(html_to_text(dh), max_chars=max_chars)

    ct = _clean_text(content_text)
    if ct:
        return truncate_for_prompt(ct, max_chars=max_chars)

    ch = _clean_text(content_html)
    if ch:
        return truncate_for_prompt(html_to_text(ch), max_chars=max_chars)

    return ""
