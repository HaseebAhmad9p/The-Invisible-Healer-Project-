# backend/app/services/llm_service.py
"""
LLM Service for Case 1: Natural conversation rephrasing.

PURPOSE:
- Rephrase database questions naturally
- Parse user's natural language answers into structured data
- Format recommendations in a friendly way

NOT PURPOSE:
- Generate medical content
- Diagnose conditions
- Add information not in database

CACHE STRATEGY (Multi-level fallback):
1. In-memory cache (fastest, ~0ms)
2. Redis cache (fast, shared)
3. Database cache (persistent, survives restarts)
4. OpenAI LLM call (slow, generates new)
5. Static fallback (instant, used if all else fails)
"""

import os
import json
import asyncio
import hashlib
import logging
from pathlib import Path
from typing import Optional
from openai import OpenAI
from dotenv import load_dotenv

from ..core.blocking_io import run_guarded_llm_call
from ..orchestrator import get_orchestrator

logger = logging.getLogger(__name__)

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

# Initialize OpenAI client with timeout
OPENAI_API_KEY = (os.getenv("OPENAI_API_KEY") or "").strip()
client = OpenAI(
    api_key=OPENAI_API_KEY,
    timeout=10.0  # 10 second timeout
) if OPENAI_API_KEY else None
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", 0.3))
_QUESTION_STYLE_VERSION = "v4"


def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


LLM_LIVE_INTAKE_ON_CACHE_MISS = _env_flag("LLM_LIVE_INTAKE_ON_CACHE_MISS", False)


def _can_use_live_intake_llm() -> bool:
    return client is not None and LLM_LIVE_INTAKE_ON_CACHE_MISS


def _static_generated_symptom_question(symptom_name: str) -> str:
    return (
        f"You mentioned having **{symptom_name}**. Could you describe how it's affecting you - "
        "for example, how severe it is or how long you've had it?"
    )


def _static_symptom_question_body(symptom_name: str, symptom_overview: str = "") -> str:
    name = (symptom_name or "").strip()
    lowered = f"{name} {symptom_overview or ''}".lower()

    if any(term in lowered for term in ["blurred vision", "blurred", "cloudy vision", "vision"]):
        return "Have you noticed any blurred or cloudy vision, or trouble seeing clearly?"
    if any(term in lowered for term in ["cold feet", "cold hands", "hands & feet", "hands and feet", "numbness", "tingling"]):
        return "Are your hands or feet feeling unusually cold, numb, or tingling?"
    if "constipation" in lowered:
        return "Have you been having constipation or trouble passing stool lately?"
    if any(term in lowered for term in ["fatigue", "tired", "tiredness", "weakness", "low energy"]):
        return "Have you been feeling more tired, weak, or low on energy than usual?"
    if any(term in lowered for term in ["pain", "ache", "aches", "soreness"]):
        return f"Has the {name.lower()} been affecting your daily activities or comfort?"

    display_name = name or "this symptom"
    return (
        f"Have you noticed how **{display_name}** is affecting you, "
        "such as getting worse, lasting longer, or interfering with daily activities?"
    )


def _cache_key(*args) -> str:
    """Generate a cache key from arguments."""
    key_string = "|".join(str(arg) for arg in args)
    return hashlib.md5(key_string.encode()).hexdigest()


def get_cache_stats() -> dict:
    """Get cache statistics."""
    return get_orchestrator().llm_cache.stats()


def clear_cache():
    """Clear the in-memory cache."""
    get_orchestrator().llm_cache.clear()


# =============================================================================
# STATIC FALLBACKS (Level 4 - Emergency)
# =============================================================================
def _static_symptom_check(
    symptom_name: str,
    health_issue_name: str,
    is_first: bool,
    symptom_overview: str = "",
) -> str:
    """Static fallback for symptom check questions."""
    if is_first:
        return (
            f"I see you're dealing with **{health_issue_name}**. "
            "Let me ask a few questions to understand how it's affecting you.\n\n"
            f"{_static_symptom_question_body(symptom_name, symptom_overview)}"
        )
    return _static_symptom_question_body(symptom_name, symptom_overview)


def _static_followup_question(symptom_name: str, question_text: str, question_type: str, options: list) -> str:
    """Static fallback for follow-up questions."""
    response = f"About your **{symptom_name}**:\n\n**{question_text}**\n\n"

    if question_type == "yes_no":
        response += "Please answer: **Yes** or **No**"
    elif question_type in ["single_choice", "multi_choice"] and options:
        response += "Options:\n"
        for i, opt in enumerate(options, 1):
            response += f"  {i}. {opt}\n"
    elif question_type == "scale_1_10":
        response += "Rate from **1** (mild) to **10** (severe)"
    elif question_type == "scale_1_5":
        response += "Rate from **1** (mild) to **5** (severe)"
    elif question_type == "duration":
        response += "Please provide the duration (e.g., '3 days', '1 week')"
    else:
        response += "Please describe in your own words"

    return response


def _static_recommendations_intro(health_issue_name: str, symptoms: list) -> str:
    """Static fallback for recommendations intro."""
    if symptoms:
        symptoms_text = ", ".join(symptoms)
        return f"Clinical note: {health_issue_name} with symptoms ({symptoms_text}). Recommended next steps are listed below."
    return f"Clinical note: {health_issue_name}. Recommended next steps are listed below."


# =============================================================================
# LLM SERVICE CLASS
# =============================================================================
class LLMService:
    """
    Service for natural language processing in chat flow.

    Uses multi-level caching:
    1. Memory cache (instant)
    2. Redis cache (fast, shared)
    3. Database cache (persistent)
    4. OpenAI LLM (slow, generates new)
    5. Static fallback (emergency)
    """

    @staticmethod
    def rephrase_symptom_check(
        symptom_name: str,
        health_issue_name: str,
        is_first_symptom: bool = False,
        symptom_overview: str = "",
    ) -> str:
        """Rephrase a symptom check question naturally with multi-level fallback."""
        normalized_overview = (symptom_overview or "").strip()
        cache_key = _cache_key(
            _QUESTION_STYLE_VERSION,
            "symptom_check",
            symptom_name,
            health_issue_name,
            is_first_symptom,
            normalized_overview,
        )

        cache = get_orchestrator().llm_cache
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        cache.record_fallback()
        result = _static_symptom_check(
            symptom_name,
            health_issue_name,
            is_first_symptom,
            normalized_overview,
        )
        cache.set(cache_key, result, "symptom_check", health_issue_name, symptom_name)
        return result

    @staticmethod
    def rephrase_followup_question(
        symptom_name: str,
        question_text: str,
        question_type: str,
        options: Optional[list] = None
    ) -> str:
        """Rephrase a follow-up question with multi-level fallback."""
        options_key = tuple(options) if options else ()
        cache_key = _cache_key(_QUESTION_STYLE_VERSION, "followup", symptom_name, question_text, question_type, options_key)

        cache = get_orchestrator().llm_cache
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        if not _can_use_live_intake_llm():
            cache.record_fallback()
            return _static_followup_question(symptom_name, question_text, question_type, options or [])

        # Level 3: OpenAI LLM
        try:
            options_text = ""
            if options:
                options_text = f"\nOptions to present: {', '.join(options)}"

            response = run_guarded_llm_call(
                client.chat.completions.create,
                model=LLM_MODEL,
                temperature=LLM_TEMPERATURE,
                messages=[
                    {
                        "role": "system",
                        "content": """You are a friendly health assistant. Rephrase follow-up questions naturally.

RULES:
- Be conversational, warm, and a little more thoughtful than a plain template
- Reference the specific symptom naturally
- Keep it short (1-2 sentences)
- If there are options, present them clearly
- Don't add medical advice"""
                    },
                    {
                        "role": "user",
                        "content": f"""Symptom being discussed: {symptom_name}
Question to rephrase: {question_text}
Question type: {question_type}{options_text}

Rephrase this question naturally, making it feel like a caring conversation."""
                    }
                ]
            )
            result = response.choices[0].message.content.strip()

            cache.set(cache_key, result, "followup", None, symptom_name)
            cache.record_llm_call()

            return result

        except Exception as e:
            logger.error(f"LLM rephrase_followup_question failed: {e}")
            cache.record_error()

        # Level 4: Static fallback
        cache.record_fallback()
        return _static_followup_question(symptom_name, question_text, question_type, options or [])

    @staticmethod
    def generate_symptom_question_from_overview(
        symptom_name: str,
        symptom_overview: str,
        health_issue_name: str,
    ) -> str:
        """Generate exactly ONE follow-up question for a symptom that has no embedded questions.
        Uses the symptom's overview text to craft a relevant, specific question."""
        cache_key = _cache_key(_QUESTION_STYLE_VERSION, "generated_symptom_q", symptom_name, health_issue_name)

        cache = get_orchestrator().llm_cache
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        if not _can_use_live_intake_llm():
            cache.record_fallback()
            return _static_generated_symptom_question(symptom_name)

        try:
            response = run_guarded_llm_call(
                client.chat.completions.create,
                model=LLM_MODEL,
                temperature=LLM_TEMPERATURE,
                max_tokens=100,
                messages=[
                    {
                        "role": "system",
                        "content": """You are a friendly health assistant. Generate exactly ONE follow-up question about a symptom the user confirmed having.

RULES:
- Read the symptom overview and ask something clinically useful
- The question should help understand severity, duration, or specific manifestation
- Be warm and conversational (1-2 sentences max)
- Do NOT diagnose or prescribe
- Ask a question that can be answered in natural language (not just yes/no)"""
                    },
                    {
                        "role": "user",
                        "content": f"""Health issue: {health_issue_name}
Symptom: {symptom_name}
Symptom overview: {symptom_overview}

Generate ONE follow-up question about this symptom."""
                    }
                ]
            )
            result = response.choices[0].message.content.strip()

            cache.set(cache_key, result, "generated_symptom_q", health_issue_name, symptom_name)
            cache.record_llm_call()

            return result

        except Exception as e:
            logger.error(f"LLM generate_symptom_question_from_overview failed: {e}")
            cache.record_error()

        # Static fallback
        cache.record_fallback()
        return _static_generated_symptom_question(symptom_name)

    @staticmethod
    def parse_yes_no_answer(user_response: str) -> Optional[bool]:
        """Parse natural language yes/no responses. Returns None if unclear."""
        response_lower = user_response.lower().strip()

        # Clear yes indicators
        yes_words = [
            "yes", "yeah", "yep", "yup", "sure", "definitely", "absolutely",
            "i do", "correct", "right", "true", "affirmative"
        ]
        for word in yes_words:
            if response_lower.startswith(word) or f" {word}" in f" {response_lower}":
                return True

        # Clear no indicators
        no_words = ["no", "nope", "nah", "not", "don't", "dont", "haven't", "havent",
                    "i don't", "i dont", "negative", "false", "none"]
        for word in no_words:
            if response_lower.startswith(word) or f" {word}" in f" {response_lower}":
                return False

        # If unclear, return None so the flow can ask for clarification
        return None

    @staticmethod
    def _normalize_choice_text(value: str) -> str:
        return " ".join((value or "").strip().lower().split())

    @staticmethod
    def _extract_numbers(value: str) -> list[float]:
        numbers: list[float] = []
        current = ""
        for char in value or "":
            if char.isdigit() or char == "." or (char == "-" and not current):
                current += char
                continue
            if current and current not in {"-", ".", "-."}:
                try:
                    numbers.append(float(current))
                except ValueError:
                    pass
            current = ""
        if current and current not in {"-", ".", "-."}:
            try:
                numbers.append(float(current))
            except ValueError:
                pass
        return numbers

    @staticmethod
    def _extract_integer_tokens(value: str) -> list[int]:
        integers: list[int] = []
        for number in LLMService._extract_numbers(value):
            if number.is_integer():
                integers.append(int(number))
        return integers

    @staticmethod
    def _extract_numeric_value(user_response: str) -> float | None:
        numbers = LLMService._extract_numbers(user_response or "")
        return numbers[0] if numbers else None

    @staticmethod
    def _extract_duration_value(user_response: str) -> tuple[float | None, str | None]:
        text = (user_response or "").strip().lower()
        words = text.replace(",", " ").replace("/", " ").replace(";", " ").split()
        for index, word in enumerate(words[:-1]):
            try:
                value = float(word)
            except ValueError:
                continue
            raw_unit = words[index + 1].strip(" .!?")
            if raw_unit.startswith(("hour", "hr")):
                return value, "hours"
            if raw_unit.startswith(("week", "wk")):
                return value, "weeks"
            if raw_unit.startswith(("month", "mo")):
                return value, "months"
            if raw_unit.startswith("day"):
                return value, "days"
        return None, None

    @staticmethod
    def _extract_scale_value(user_response: str, max_val: int) -> int | None:
        numeric = LLMService._extract_numeric_value(user_response)
        if numeric is not None:
            rounded = int(round(numeric))
            if 1 <= rounded <= max_val:
                return rounded

        lowered = (user_response or "").lower()
        if "unbearable" in lowered or "worst" in lowered or "extreme" in lowered:
            return max_val
        if "severe" in lowered:
            return max(2, round(max_val * 0.8))
        if "moderate" in lowered:
            return max(2, round(max_val * 0.5))
        if "mild" in lowered or "slight" in lowered:
            return max(1, round(max_val * 0.3))
        return None

    @staticmethod
    def _match_single_choice_option(user_response: str, options: list[str]) -> str | None:
        normalized_response = LLMService._normalize_choice_text(user_response)
        if not normalized_response or not options:
            return None

        for digit in LLMService._extract_integer_tokens(normalized_response):
            index = digit - 1
            if 0 <= index < len(options):
                return options[index]

        normalized_options = [(option, LLMService._normalize_choice_text(option)) for option in options]

        for option, normalized_option in normalized_options:
            if normalized_response == normalized_option:
                return option

        for option, normalized_option in normalized_options:
            if normalized_option and normalized_option in normalized_response:
                return option

        for option, normalized_option in normalized_options:
            if normalized_option and normalized_response in normalized_option:
                return option

        return None

    @staticmethod
    def _match_multi_choice_options(user_response: str, options: list[str]) -> list[str]:
        normalized_response = LLMService._normalize_choice_text(user_response)
        if not normalized_response or not options:
            return []

        matches: list[str] = []
        seen: set[str] = set()

        for digit in LLMService._extract_integer_tokens(normalized_response):
            index = digit - 1
            if 0 <= index < len(options):
                option = options[index]
                if option not in seen:
                    seen.add(option)
                    matches.append(option)

        for option in options:
            normalized_option = LLMService._normalize_choice_text(option)
            if normalized_option and normalized_option in normalized_response and option not in seen:
                seen.add(option)
                matches.append(option)

        if matches:
            return matches

        split_text = normalized_response.replace(",", " ").replace("/", " ").replace(";", " ")
        raw_segments = []
        current: list[str] = []
        for word in split_text.split():
            if word == "and":
                if current:
                    raw_segments.append(" ".join(current))
                    current = []
                continue
            current.append(word)
        if current:
            raw_segments.append(" ".join(current))
        segments = [LLMService._normalize_choice_text(segment) for segment in raw_segments if LLMService._normalize_choice_text(segment)]
        normalized_options = {LLMService._normalize_choice_text(option): option for option in options}
        for segment in segments:
            option = normalized_options.get(segment)
            if option and option not in seen:
                seen.add(option)
                matches.append(option)

        return matches

    @staticmethod
    def parse_answer(
        user_response: str,
        question_type: str,
        options: Optional[list] = None
    ) -> dict:
        """Parse natural language answers into structured data."""
        result = {"raw": user_response}

        if question_type == "yes_no":
            parsed = LLMService.parse_yes_no_answer(user_response)
            result["value"] = parsed
            if parsed is None:
                result["needs_clarification"] = True
            return result

        if question_type == "duration":
            duration_value, duration_unit = LLMService._extract_duration_value(user_response)
            if duration_value is not None:
                result["value"] = duration_value
                result["unit"] = duration_unit
                return result

        if question_type in ["scale_1_10", "scale_1_5"]:
            max_val = 10 if question_type == "scale_1_10" else 5
            scale_value = LLMService._extract_scale_value(user_response, max_val)
            if scale_value is not None:
                result["value"] = scale_value
                return result

        if question_type == "numeric":
            numeric_value = LLMService._extract_numeric_value(user_response)
            if numeric_value is not None:
                result["value"] = numeric_value
                return result

        if question_type == "single_choice" and options:
            matched_option = LLMService._match_single_choice_option(user_response, options)
            if matched_option:
                result["choice"] = matched_option
                result["value"] = matched_option
                return result

        if question_type == "multi_choice" and options:
            matched_options = LLMService._match_multi_choice_options(user_response, options)
            if matched_options:
                result["choices"] = matched_options
                result["value"] = matched_options
                return result

        if not _can_use_live_intake_llm():
            result["value"] = user_response
            result["llm_disabled"] = True
            return result

        try:
            if question_type == "duration":
                response = run_guarded_llm_call(
                    client.chat.completions.create,
                    model=LLM_MODEL,
                    temperature=0,
                    messages=[
                        {
                            "role": "system",
                            "content": """Extract duration from text. Return JSON only: {"value": number, "unit": "days"|"hours"|"weeks"|"months"}
If unclear, estimate. If no duration found, return {"value": null, "unit": null}"""
                        },
                        {
                            "role": "user",
                            "content": f"Extract duration: \"{user_response}\""
                        }
                    ]
                )
                parsed = json.loads(response.choices[0].message.content.strip())
                result.update(parsed)

            elif question_type in ["scale_1_10", "scale_1_5"]:
                max_val = 10 if question_type == "scale_1_10" else 5
                response = run_guarded_llm_call(
                    client.chat.completions.create,
                    model=LLM_MODEL,
                    temperature=0,
                    messages=[
                        {
                            "role": "system",
                            "content": f"""Extract severity rating from text. Return JSON only: {{"value": number}}
Scale is 1-{max_val}. Convert words like "mild"=2-3, "moderate"=4-6, "severe"=7-9, "unbearable"=10.
If unclear, estimate based on tone. If no rating found, return {{"value": 5}}"""
                        },
                        {
                            "role": "user",
                            "content": f"Extract severity (1-{max_val}): \"{user_response}\""
                        }
                    ]
                )
                parsed = json.loads(response.choices[0].message.content.strip())
                result.update(parsed)

            elif question_type == "single_choice" and options:
                response = run_guarded_llm_call(
                    client.chat.completions.create,
                    model=LLM_MODEL,
                    temperature=0,
                    messages=[
                        {
                            "role": "system",
                            "content": f"""Match user response to one of these options: {options}
Return JSON only: {{"choice": "exact option text"}}
Pick the closest match. If unclear, pick the most likely one."""
                        },
                        {
                            "role": "user",
                            "content": f"Match to option: \"{user_response}\""
                        }
                    ]
                )
                parsed = json.loads(response.choices[0].message.content.strip())
                result.update(parsed)
                if parsed.get("choice") and "value" not in result:
                    result["value"] = parsed.get("choice")

            elif question_type == "multi_choice" and options:
                response = run_guarded_llm_call(
                    client.chat.completions.create,
                    model=LLM_MODEL,
                    temperature=0,
                    messages=[
                        {
                            "role": "system",
                            "content": f"""Match the user response to any of these options: {options}
Return JSON only: {{"choices": ["exact option text"]}}
Include every option clearly selected by the user. If none match, return {{"choices": []}}."""
                        },
                        {
                            "role": "user",
                            "content": f"Match to options: \"{user_response}\""
                        }
                    ]
                )
                parsed = json.loads(response.choices[0].message.content.strip())
                result.update(parsed)
                if isinstance(parsed.get("choices"), list):
                    result["value"] = parsed.get("choices")

            else:
                result["value"] = user_response

        except Exception as e:
            logger.error(f"LLM parse_answer failed: {e}")
            result["value"] = user_response
            result["parse_error"] = str(e)

        return result

    @staticmethod
    def format_recommendations_intro(
        health_issue_name: str,
        confirmed_symptoms: list[str]
    ) -> str:
        """Generate a natural intro for recommendations with multi-level fallback."""
        symptoms_key = tuple(sorted(confirmed_symptoms)) if confirmed_symptoms else ()
        cache_key = _cache_key("recommendations_intro", health_issue_name, symptoms_key)

        cache = get_orchestrator().llm_cache
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        if not _can_use_live_intake_llm():
            cache.record_fallback()
            return _static_recommendations_intro(health_issue_name, confirmed_symptoms)

        # Level 3: OpenAI LLM
        try:
            symptoms_text = ", ".join(confirmed_symptoms) if confirmed_symptoms else "your symptoms"

            response = run_guarded_llm_call(
                client.chat.completions.create,
                model=LLM_MODEL,
                temperature=LLM_TEMPERATURE,
                messages=[
                    {
                        "role": "system",
                        "content": """Write a brief, clinical intro for health recommendations.
Keep it to 1-2 sentences. Professional and neutral tone.
Do not give medical advice; only introduce that recommendations follow."""
                    },
                    {
                        "role": "user",
                        "content": f"""Health issue: {health_issue_name}
Symptoms confirmed: {symptoms_text}

Write a brief intro before showing recommendations."""
                    }
                ]
            )
            result = response.choices[0].message.content.strip()

            cache.set(cache_key, result, "recommendations_intro", health_issue_name, None)
            cache.record_llm_call()

            return result

        except Exception as e:
            logger.error(f"LLM format_recommendations_intro failed: {e}")
            cache.record_error()

        # Level 4: Static fallback
        cache.record_fallback()
        return _static_recommendations_intro(health_issue_name, confirmed_symptoms)

    @staticmethod
    def answer_followup_question(
        user_question: str,
        health_issue_name: str,
        confirmed_symptoms: list[str],
        remedies: list[dict],
        products: list[dict]
    ) -> str:
        """
        Answer user's follow-up questions after recommendations.

        Uses ONLY the provided data - no hallucination.
        Questions could be about:
        - The health issue/disease
        - Recommended remedies
        - Recommended products
        - Symptoms they confirmed
        """
        # Build context from database data
        context_parts = []

        # Health issue context
        context_parts.append(f"Health Issue: {health_issue_name}")

        # Symptoms context
        if confirmed_symptoms:
            context_parts.append(f"Confirmed Symptoms: {', '.join(confirmed_symptoms)}")

        # Remedies context
        if remedies:
            remedies_text = []
            for r in remedies:
                name = r.get("name", "Unknown")
                description = r.get("description", "")
                instructions = r.get("instructions", "")
                remedy_info = f"- {name}"
                if description:
                    remedy_info += f": {description}"
                if instructions:
                    remedy_info += f" (Instructions: {instructions})"
                remedies_text.append(remedy_info)
            context_parts.append(f"Recommended Remedies:\n" + "\n".join(remedies_text))

        # Products context
        if products:
            products_text = []
            for p in products:
                name = p.get("name", "Unknown")
                description = p.get("description", "")
                usage = p.get("usage", "")
                product_info = f"- {name}"
                if description:
                    product_info += f": {description}"
                if usage:
                    product_info += f" (Usage: {usage})"
                products_text.append(product_info)
            context_parts.append(f"Recommended Products:\n" + "\n".join(products_text))

        full_context = "\n\n".join(context_parts)

        if client is None:
            return "I can only answer based on the saved recommendations and context in this session."

        try:
            response = run_guarded_llm_call(
                client.chat.completions.create,
                model=LLM_MODEL,
                temperature=0.3,
                messages=[
                    {
                        "role": "system",
                        "content": """You are a friendly health assistant answering follow-up questions.

CRITICAL RULES:
- ONLY use information from the provided context
- If the answer is not in the context, say "I don't have information about that in our database"
- Do NOT make up medical information
- Do NOT diagnose or prescribe
- Be helpful, warm, and conversational
- Keep answers concise (2-4 sentences)
- If asked about something outside the context, politely redirect to the information you DO have"""
                    },
                    {
                        "role": "user",
                        "content": f"""CONTEXT (use ONLY this information):
{full_context}

USER QUESTION: {user_question}

Answer based ONLY on the context above. If the information isn't there, say so."""
                    }
                ]
            )
            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"LLM answer_followup_question failed: {e}")
            get_orchestrator().llm_cache.record_error()
            return "I'm sorry, I'm having trouble answering that right now. Could you try asking again?"


# Singleton instance
llm_service = LLMService()


# =============================================================================
# CACHE PRE-WARMING (Async, non-blocking)
# =============================================================================
async def prewarm_cache():
    """
    Pre-warm the LLM cache on server startup.

    1. Loads existing LLM cache entries into L1/L2 (fast)
    2. Generates missing entries in background (non-blocking)
    """
    logger.info("Cache pre-warming starting...")
    orchestrator = get_orchestrator()
    loaded_count = await asyncio.to_thread(orchestrator.llm_cache.prewarm)
    logger.info("Cache pre-warm: Loaded %s items from database cache to memory", loaded_count)

    if not LLM_LIVE_INTAKE_ON_CACHE_MISS:
        logger.info("Cache pre-warm: Live intake LLM generation disabled; loaded existing cache entries only")
        return

    # Step 2: Schedule background generation (don't block startup)
    asyncio.create_task(_prewarm_generate_missing())
    logger.info("Cache pre-warm: Background generation scheduled")


async def _prewarm_generate_missing():
    """Generate missing cache entries in background (non-blocking)."""
    await asyncio.sleep(1)  # Let server fully start first
    logger.info("Cache pre-warm: Starting background cache generation...")

    try:
        orchestrator = get_orchestrator()
        cache = orchestrator.llm_cache

        health_issues = orchestrator.get_dataset("health_issues")
        symptoms = orchestrator.get_dataset("symptoms")
        symptoms_map = {s["id"]: s for s in symptoms}

        links = orchestrator.get_dataset("disease_symptoms")

        # Build mapping
        issue_links = {}
        for link in links:
            disease_id = link["disease_id"]
            if disease_id not in issue_links:
                issue_links[disease_id] = []
            issue_links[disease_id].append(link)

        new_cached = 0
        skipped = 0

        for health_issue in health_issues:
            issue_id = health_issue["id"]
            issue_name = health_issue["name"]
            symptom_links = issue_links.get(issue_id, [])

            def _sort_weight(raw: object) -> float:
                try:
                    return float(raw)
                except (TypeError, ValueError):
                    return 0.0

            symptom_links = sorted(
                symptom_links,
                key=lambda link: (
                    not bool(link.get("is_hallmark", False)),
                    -_sort_weight(link.get("weight")),
                ),
            )

            for i, link in enumerate(symptom_links):
                symptom_id = link.get("symptom_id")
                symptom = symptoms_map.get(symptom_id)
                if not symptom:
                    continue

                symptom_name = symptom["name"]
                symptom_overview = symptom.get("overview", "") or ""
                is_first = (i == 0)

                # Check if already cached before calling LLM
                cache_key = _cache_key("symptom_check", symptom_name, issue_name, is_first, symptom_overview)
                if not cache.peek(cache_key):
                    llm_service.rephrase_symptom_check(
                        symptom_name,
                        issue_name,
                        is_first,
                        symptom_overview=symptom_overview,
                    )
                    new_cached += 1
                    await asyncio.sleep(0.1)  # Rate limit
                else:
                    skipped += 1

                # Also cache non-first version
                if is_first:
                    cache_key = _cache_key("symptom_check", symptom_name, issue_name, False, symptom_overview)
                    if not cache.peek(cache_key):
                        llm_service.rephrase_symptom_check(
                            symptom_name,
                            issue_name,
                            False,
                            symptom_overview=symptom_overview,
                        )
                        new_cached += 1
                        await asyncio.sleep(0.1)
                    else:
                        skipped += 1

                # Pre-cache follow-up questions
                questions = link.get("questions", []) or []
                for question in questions:
                    question_text = question.get("text", "")
                    question_type = question.get("type", "free_text")
                    options = question.get("options", [])

                    if question_text:
                        options_key = tuple(options) if options else ()
                        cache_key = _cache_key("followup", symptom_name, question_text, question_type, options_key)
                        if not cache.peek(cache_key):
                            llm_service.rephrase_followup_question(symptom_name, question_text, question_type, options)
                            new_cached += 1
                            await asyncio.sleep(0.1)
                        else:
                            skipped += 1

            # Pre-cache recommendations intro
            symptom_names = [
                symptoms_map[link.get("symptom_id")]["name"]
                for link in symptom_links
                if link.get("symptom_id") in symptoms_map
            ]

            cache_key = _cache_key("recommendations_intro", issue_name, ())
            if not cache.peek(cache_key):
                llm_service.format_recommendations_intro(issue_name, [])
                new_cached += 1
                await asyncio.sleep(0.1)
            else:
                skipped += 1

            if symptom_names:
                symptoms_key = tuple(sorted(symptom_names))
                cache_key = _cache_key("recommendations_intro", issue_name, symptoms_key)
                if not cache.peek(cache_key):
                    llm_service.format_recommendations_intro(issue_name, symptom_names)
                    new_cached += 1
                    await asyncio.sleep(0.1)
                else:
                    skipped += 1

        stats = get_cache_stats()
        logger.info(f"Cache pre-warm complete! New: {new_cached}, Skipped: {skipped}")
        logger.debug(f"Cache stats: {stats}")

    except Exception as e:
        logger.error(f"Cache pre-warm error: {e}")
        get_orchestrator().llm_cache.record_error()
