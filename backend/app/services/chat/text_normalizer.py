"""
Utilities for normalizing assistant-facing chat text.
"""

from __future__ import annotations

import re


_REPLACEMENTS = (
    ("\u2022", "-"),
    ("\u2013", "-"),
    ("\u2014", "-"),
    ("\u2011", "-"),
    ("\u2026", "..."),
    ("\u2018", "'"),
    ("\u2019", "'"),
    ("\u201c", '"'),
    ("\u201d", '"'),
    ("\xa0", " "),
)


def normalize_chat_text(value: object) -> str:
    """Normalize punctuation and spacing for assistant responses."""
    if value is None:
        return ""

    text = str(value).replace("\r\n", "\n").replace("\r", "\n")
    for source, target in _REPLACEMENTS:
        text = text.replace(source, target)

    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
