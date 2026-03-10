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

import re
from typing import Optional


_RE_SCRIPT = re.compile(r"<script\b[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL)
_RE_STYLE = re.compile(r"<style\b[^>]*>.*?</style>", re.IGNORECASE | re.DOTALL)
_RE_TAGS = re.compile(r"<[^>]+>")
_RE_WS = re.compile(r"\s+")


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def html_to_text(html: str) -> str:
    """Very small 'good enough' HTML -> text for prompts (no external deps)."""
    s = _clean_text(html)
    if not s:
        return ""
    s = _RE_SCRIPT.sub(" ", s)
    s = _RE_STYLE.sub(" ", s)
    # preserve some block structure
    s = re.sub(r"</(p|div|li|h1|h2|h3|br)\s*>", "\n", s, flags=re.IGNORECASE)
    s = _RE_TAGS.sub(" ", s)
    s = _RE_WS.sub(" ", s).strip()
    # restore lightweight newlines (from the block tags above)
    s = re.sub(r"\s*\n\s*", "\n", s).strip()
    return s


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