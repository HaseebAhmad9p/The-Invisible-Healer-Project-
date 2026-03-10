# backend/app/core/llm_rules.py
import os
import logging
from pathlib import Path
import openai
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load .env
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", 0.2))

openai.api_key = OPENAI_API_KEY

logger.info(f"LLM initialized - Model: {LLM_MODEL}, Temperature: {LLM_TEMPERATURE}")

# Context restriction prompt
SYSTEM_PROMPT = """
You are The Invisible Healer Conversation Engine.

ROLE:
- You DO NOT have medical knowledge.
- You DO NOT answer from training data.
- You ONLY work with the data provided in CONTEXT.

RULES:
- Symptoms, health-issue symptom-link questions, and categories are the ONLY source of truth.
- Ask or answer ONLY using provided health-issue-context questions.
- If user asks something outside the context, reply:
  "I don't have this information in my system."

IMPORTANT:
- You never diagnose.
- You never add new symptoms.
- You never add new medical facts.
"""

def generate_response(prompt: str, context: str = "") -> str:
    """
    Generate a response using LLM, restricted to provided context.
    """
    logger.debug(f"LLM generate_response called - prompt length: {len(prompt)}, context length: {len(context)}")

    system_message = SYSTEM_PROMPT + "\n\nCONTEXT:\n" + context

    try:
        response = openai.ChatCompletion.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            temperature=LLM_TEMPERATURE
        )
        usage = response.usage
        logger.debug(f"LLM token usage - prompt: {usage.prompt_tokens}, completion: {usage.completion_tokens}, total: {usage.total_tokens}")

        reply = response.choices[0].message.content
        return reply

    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        return f"[ERROR] LLM call failed: {e}"
