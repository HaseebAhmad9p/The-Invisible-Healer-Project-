import json
import logging
import os
from pathlib import Path
from functools import lru_cache
from typing import Optional

from openai import OpenAI
from dotenv import load_dotenv

from ...core.config import get_settings

load_dotenv(Path(__file__).resolve().parents[3] / ".env")

logger = logging.getLogger(__name__)

_settings = get_settings()
OPENAI_API_KEY = (_settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY") or "").strip()
if OPENAI_API_KEY:
    os.environ.setdefault("OPENAI_API_KEY", OPENAI_API_KEY)

client = OpenAI(api_key=OPENAI_API_KEY, timeout=10.0) if OPENAI_API_KEY else None
LLM_MODEL = os.getenv("LLM_MODEL", _settings.LLM_MODEL or "gpt-4o-mini")

# Cache results to avoid duplicate LLM calls for same message
@lru_cache(maxsize=100)
def _cached_analyze(text: str) -> str:
    """Cached LLM call - returns JSON string."""
    return _call_llm_for_greeting(text)


def _call_llm_for_greeting(text: str) -> str:
    """Make the actual LLM call for greeting analysis."""
    system_prompt = """You analyze user messages for greetings. Understand naturally - don't rely on exact spelling.

Greetings include:
- English: hi, hello, hey, yo, good morning/afternoon/evening
- Islamic: assalamu alaikum, salam, AoA (and all spelling variations)
- Any polite opening like "how are you"

Name introductions include:
- "I am Muhammad", "I'm Ali", "my name is Sarah", "this is Ahmed"
- The name comes AFTER phrases like "i am", "i'm", "my name is", "this is"

Respond with JSON only:
{
  "is_greeting": true/false,
  "is_pure_greeting": true/false,
  "extracted_name": "Name" or null,
  "remaining_content": "text after greeting/name" or ""
}

Examples:
- "hi" → {"is_greeting": true, "is_pure_greeting": true, "extracted_name": null, "remaining_content": ""}
- "hello i am ali" → {"is_greeting": true, "is_pure_greeting": true, "extracted_name": "Ali", "remaining_content": ""}
- "aoa i have fever" → {"is_greeting": true, "is_pure_greeting": false, "extracted_name": null, "remaining_content": "i have fever"}
- "salam bro my name is ahmed i have headache" → {"is_greeting": true, "is_pure_greeting": false, "extracted_name": "Ahmed", "remaining_content": "i have headache"}
- "i have stomach pain" → {"is_greeting": false, "is_pure_greeting": false, "extracted_name": null, "remaining_content": "i have stomach pain"}
"""

    response = client.chat.completions.create(
        model=LLM_MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Analyze: \"{text}\""}
        ]
    )

    result_text = response.choices[0].message.content.strip()

    # Clean markdown formatting if present
    if result_text.startswith("```"):
        result_text = result_text.split("```")[1]
        if result_text.startswith("json"):
            result_text = result_text[4:]

    return result_text.strip()


def analyze_greeting(text: str) -> dict:
    """
    Use LLM to understand if message is a greeting and extract any name.
    Results are cached to avoid duplicate LLM calls.

    Returns:
        {
            "is_greeting": bool,       # Message starts with/is a greeting
            "is_pure_greeting": bool,  # Only greeting, no other content
            "extracted_name": str|None, # Name if user introduced themselves
            "remaining_content": str    # Content after greeting (if any)
        }
    """
    if not text or not text.strip():
        return {
            "is_greeting": False,
            "is_pure_greeting": False,
            "extracted_name": None,
            "remaining_content": ""
        }

    try:
        # Use cached LLM call
        result_text = _cached_analyze(text.strip())
        result = json.loads(result_text)

        return {
            "is_greeting": result.get("is_greeting", False),
            "is_pure_greeting": result.get("is_pure_greeting", False),
            "extracted_name": result.get("extracted_name"),
            "remaining_content": result.get("remaining_content", "")
        }

    except Exception as e:
        logger.error(f"Greeting analysis failed: {e}")
        return {
            "is_greeting": False,
            "is_pure_greeting": False,
            "extracted_name": None,
            "remaining_content": text
        }


def is_pure_greeting(text: str) -> bool:
    """Check if message is purely a greeting (no other content)."""
    result = analyze_greeting(text)
    return result["is_pure_greeting"]


def strip_leading_greeting(text: str) -> tuple[bool, str]:
    """
    Detect greeting at the START and return:
    (greeting_found, remaining_text_after_greeting)
    """
    result = analyze_greeting(text)
    return result["is_greeting"], result["remaining_content"]


def extract_name(text: str) -> Optional[str]:
    """Extract user's name if they introduced themselves."""
    result = analyze_greeting(text)
    return result["extracted_name"]


def greeting_reply_for_state(state: str, user_message: str = "") -> str:
    """
    Generate greeting response based on conversation state.
    If user introduced themselves, personalize the response.
    """
    result = analyze_greeting(user_message)
    name = result["extracted_name"]

    hello_line = f"Hello {name}! 👋" if name else "Hello! 👋"

    if state == "asking_questions":
        return (
            f"{hello_line}\n\n"
            "To continue, please answer the question above (e.g., **Yes/No** or the option number)."
        )

    return (
        f"{hello_line}\n\n"
        "Please describe your symptoms (what you feel, where it is, and since when). "
        "Example: *\"I have fever and sore throat for 2 days.\"*"
    )
