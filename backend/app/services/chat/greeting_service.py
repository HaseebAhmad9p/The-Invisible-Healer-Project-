"""
Deterministic greeting parsing for the chat API.

This replaces the previous LLM-based greeting detector. Greeting analysis is a
good fit for fast, predictable regex parsing and should not require a model
call in production.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Optional

_RE_GREETING_PREFIX = re.compile(
    r"^(?:\s*(?:hi|hello|hey|salam|assalamu alaikum|assalamualaikum|asalam o alaikum|"
    r"assalam o alaikum|aoa|good morning|good afternoon|good evening|greetings)"
    r"[\s,!.]*)+",
    re.IGNORECASE,
)
_RE_OPTIONAL_FILLER = re.compile(r"^\s*(?:bro|buddy|sir|dear|team|doctor)\b[\s,!.]*", re.IGNORECASE)
_RE_NAME_PREFIX = re.compile(
    r"^\s*(?:i am|i'm|my name is|this is)\s+([A-Za-z][A-Za-z' -]{0,40})(?=$|[\s,!.])",
    re.IGNORECASE,
)
_RE_SPACE = re.compile(r"\s+")


def _normalize_space(text: str) -> str:
    return _RE_SPACE.sub(" ", (text or "").strip())


def _clean_tail(text: str) -> str:
    return _normalize_space((text or "").lstrip(" ,.!?;:"))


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

    remaining = raw
    greeting_found = False
    extracted_name: str | None = None

    greeting_match = _RE_GREETING_PREFIX.match(remaining)
    if greeting_match:
        greeting_found = True
        remaining = _clean_tail(remaining[greeting_match.end():])
        filler_match = _RE_OPTIONAL_FILLER.match(remaining)
        if filler_match:
            remaining = _clean_tail(remaining[filler_match.end():])

        name_match = _RE_NAME_PREFIX.match(remaining)
        if name_match:
            extracted_name = _normalize_name(name_match.group(1))
            remaining = _clean_tail(remaining[name_match.end():])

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
