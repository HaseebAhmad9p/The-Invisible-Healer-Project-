"""
Legacy greeting helpers.

The chat runtime now lets the intent model handle greetings. These helpers are
kept pattern-parser-free for any older caller that still imports them.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

_GREETINGS = (
    "assalamu alaikum",
    "assalam o alaikum",
    "asalam o alaikum",
    "assalamualaikum",
    "good morning",
    "good afternoon",
    "good evening",
    "greetings",
    "salam",
    "hello",
    "hey",
    "hi",
    "aoa",
)
_FILLERS = {"bro", "buddy", "sir", "dear", "team", "doctor"}
_NAME_PREFIXES = ("my name is ", "this is ", "i am ", "i'm ")


def _normalize_space(text: str) -> str:
    return " ".join((text or "").split())


def _clean_tail(text: str) -> str:
    return _normalize_space((text or "").lstrip(" ,.!?;:"))


def _strip_greeting_prefix(text: str) -> tuple[bool, str]:
    remaining = _normalize_space(text)
    lowered = remaining.lower()
    found = False
    changed = True
    while changed and lowered:
        changed = False
        for greeting in _GREETINGS:
            if lowered == greeting or lowered.startswith(f"{greeting} ") or lowered.startswith(f"{greeting},"):
                remaining = _clean_tail(remaining[len(greeting):])
                lowered = remaining.lower()
                found = True
                changed = True
                break
    words = remaining.split()
    if words and words[0].lower().strip(" ,.!?;:") in _FILLERS:
        remaining = _clean_tail(" ".join(words[1:]))
    return found, remaining


def _normalize_name(name: str) -> str:
    raw = _normalize_space(name)
    parts = [part.capitalize() for part in raw.split() if part]
    return " ".join(parts)


@lru_cache(maxsize=256)
def analyze_greeting(text: str) -> dict:
    """
    Parse greeting-only or greeting-prefixed messages without using an LLM.
    """
    raw = _normalize_space(text)
    if not raw:
        return {
            "is_greeting": False,
            "is_pure_greeting": False,
            "extracted_name": None,
            "remaining_content": "",
        }

    greeting_found, remaining = _strip_greeting_prefix(raw)
    extracted_name: str | None = None

    if greeting_found:
        lowered = remaining.lower()
        for prefix in _NAME_PREFIXES:
            if lowered.startswith(prefix):
                name = remaining[len(prefix):].strip(" ,.!?")
                extracted_name = _normalize_name(name)
                remaining = ""
                break

    return {
        "is_greeting": greeting_found,
        "is_pure_greeting": bool(greeting_found and not remaining),
        "extracted_name": extracted_name,
        "remaining_content": remaining,
    }


def is_pure_greeting(text: str) -> bool:
    """Return True when the message is only a greeting and nothing else."""
    return bool(analyze_greeting(text).get("is_pure_greeting"))


def strip_leading_greeting(text: str) -> tuple[bool, str]:
    """
    Strip a greeting prefix and return ``(greeting_found, remaining_content)``.
    """
    result = analyze_greeting(text)
    return bool(result.get("is_greeting")), result.get("remaining_content", "")


def extract_name(text: str) -> Optional[str]:
    """Extract an introduced user name from a greeting-prefixed message."""
    return analyze_greeting(text).get("extracted_name")


def greeting_reply_for_state(state: str, user_message: str = "") -> str:
    """
    Generate a short state-aware greeting response.
    """
    name = extract_name(user_message)
    hello_line = f"Hello {name}!" if name else "Hello!"

    if state in {
        "checking_symptom",
        "asking_symptom_questions",
        "asking_option_qualifiers",
        "asking_option_inclusion",
        "asking_option_followups",
    }:
        return (
            f"{hello_line}\n\n"
            "To continue, please answer the current question with the option, yes/no, or the requested detail."
        )

    if state in {"recommendations", "follow_up"}:
        return (
            f"{hello_line}\n\n"
            "You can ask a follow-up question about your condition, symptoms, products, remedies, or foods."
        )

    return (
        f"{hello_line}\n\n"
        "Please describe your symptoms, where you feel them, and since when. "
        'Example: "I have fever and sore throat for 2 days."'
    )
