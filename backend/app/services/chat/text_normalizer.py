"""
Utilities for normalizing assistant-facing chat text.
"""

from __future__ import annotations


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

    lines = [line.rstrip(" \t") for line in text.split("\n")]
    normalized_lines: list[str] = []
    blank_count = 0
    for line in lines:
        if line.strip():
            blank_count = 0
            normalized_lines.append(line)
            continue
        blank_count += 1
        if blank_count <= 1:
            normalized_lines.append("")
    return "\n".join(normalized_lines).strip()
