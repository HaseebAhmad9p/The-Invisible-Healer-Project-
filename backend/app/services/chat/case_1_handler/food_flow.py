"""
Food flow (Case 1 / Track: food) — doc_text/doc_html approach.

Rules:
1) If food NOT found in dataset -> "not found" (NO LLM).
2) If food found:
   - If asked info exists in DB fields -> answer from DB.
   - If asked info missing -> LLM answers using:
       Primary: doc_text/doc_html (LLM fallback knowledge)
       Fallback: content_text/content_html
       Fallback: short fields (overview, benefits, risks)
   - Optionally allow general knowledge ONLY if doc/content knowledge is empty.

UPDATED (important):
- This project uses ONLY case_type/case = 1 (or None initially).
- Track identity is stored in session["case_1_track"] = "food"
- We keep this flow entirely under case_1 / case_1_track.
- Food matching: name, aliases, tags.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any

from ....core.blocking_io import run_blocking_io, run_guarded_llm_call
from ....orchestrator import get_orchestrator
from ....schemas.chat import ChatApiResponse, ChatNormalResponse, ChatTurn
from ....services.llm_service import client, LLM_MODEL, LLM_TEMPERATURE
from ..followup import find_entity_mentions
from ..session_manager import get_session_manager
from .doc_solver import pick_llm_knowledge_text

logger = logging.getLogger(__name__)

_RE_START_OVER = re.compile(r"\b(restart|start over|new|reset)\b", re.IGNORECASE)

ALLOW_GENERAL_KNOWLEDGE_IF_NO_DOC = True


# -----------------------------
# Helpers
# -----------------------------
def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _dataset(name: str) -> list[dict]:
    ds = get_orchestrator().get_dataset(name) or []
    return ds if isinstance(ds, list) else []


def _format_list(lines: list[str]) -> str:
    items = [_clean_text(x) for x in lines if _clean_text(x)]
    if not items:
        return "Not available."
    return "\n".join([f"- {x}" for x in items])


def _food_ctx(food: dict) -> dict[str, Any]:
    """Extract all relevant fields from a food entity."""
    return {
        "id": _clean_text(food.get("id")),
        "name": _clean_text(food.get("name")),
        "category_id": _clean_text(food.get("category_id")),
        "overview": _clean_text(food.get("overview")) or None,
        "benefits": food.get("benefits") if isinstance(food.get("benefits"), list) else [],
        "risks": food.get("risks") if isinstance(food.get("risks"), list) else [],
        "nutritional_context": food.get("nutritional_context") if isinstance(food.get("nutritional_context"), dict) else {},
        "preparation_tips": _clean_text(food.get("preparation_tips")) or None,
        "serving_suggestions": _clean_text(food.get("serving_suggestions")) or None,
        "tags": food.get("tags") if isinstance(food.get("tags"), list) else [],
        "aliases": food.get("aliases") if isinstance(food.get("aliases"), list) else [],
        "image_url": _clean_text(food.get("image_url")) or None,
        "content_text": _clean_text(food.get("content_text")) or None,
        "content_html": _clean_text(food.get("content_html")) or None,
        "doc_text": _clean_text(food.get("doc_text")) or None,
        "doc_html": _clean_text(food.get("doc_html")) or None,
        "content_json": food.get("content_json") if isinstance(food.get("content_json"), dict) else None,
    }


def _alias_strings(food: dict) -> list[str]:
    """Collect alias-ish strings from aliases and tags."""
    vals: list[str] = []
    for key in ("aliases", "tags", "keywords"):
        v = food.get(key)
        if isinstance(v, list):
            vals.extend([_clean_text(x) for x in v if _clean_text(x)])
        elif isinstance(v, str):
            t = _clean_text(v)
            if t:
                vals.append(t)
    return [x for x in vals if x]


def _search_food(user_message: str) -> dict | None:
    msg = (user_message or "").strip()
    if not msg:
        return None

    foods = _dataset("foods")
    if not foods:
        logger.warning("No foods dataset loaded.")
        return None

    msg_l = msg.lower()

    # 1) ID token match: food_xxx
    m = re.search(r"\b(food_[a-z0-9_]+)\b", msg_l)
    if m:
        fid = m.group(1)
        for f in foods:
            if _clean_text(f.get("id")).lower() == fid:
                return f

    # 2) Entity mention match (your existing helper)
    matched = find_entity_mentions(
        msg,
        foods,
        name_keys=("name",),
        alias_keys=("aliases", "tags", "keywords"),
    )
    if matched:
        return matched[0]

    # 3) Substring fallback (case‑insensitive)
    needle = re.sub(r"\s+", " ", msg_l).strip()
    if not needle:
        return None

    best: dict | None = None
    best_score = 0

    for f in foods:
        name = _clean_text(f.get("name") or f.get("title") or f.get("display_name")).lower()
        aliases = [a.lower() for a in _alias_strings(f)]
        haystack = [name] + aliases

        for h in haystack:
            h_norm = re.sub(r"\s+", " ", h).strip()
            if not h_norm:
                continue

            if needle == h_norm:
                return f  # perfect match

            if needle in h_norm or h_norm in needle:
                # score by overlap length; picks best partial match
                score = min(len(needle), len(h_norm))
                if score > best_score:
                    best_score = score
                    best = f

    return best


# -----------------------------
# Intent detection
# -----------------------------
def _wants_overview(q: str) -> bool:
    return any(k in q for k in ["overview", "what is", "tell me about", "describe"])


def _wants_benefits(q: str) -> bool:
    return any(k in q for k in ["benefit", "benefits", "good for", "helpful", "advantage"])


def _wants_risks(q: str) -> bool:
    return any(k in q for k in ["risk", "risks", "side effect", "bad", "harmful", "precaution", "caution"])


def _wants_nutrition(q: str) -> bool:
    return any(k in q for k in ["nutrition", "nutrients", "vitamin", "mineral", "protein", "fat", "carb"])


def _wants_preparation(q: str) -> bool:
    return any(k in q for k in ["prepare", "preparation", "cook", "recipe", "how to eat"])


def _wants_serving(q: str) -> bool:
    return any(k in q for k in ["serving", "servings", "how much", "portion", "amount"])


def _requested_topics(user_message: str) -> set[str]:
    q = (user_message or "").lower()
    topics: set[str] = set()
    if _wants_overview(q):
        topics.add("overview")
    if _wants_benefits(q):
        topics.add("benefits")
    if _wants_risks(q):
        topics.add("risks")
    if _wants_nutrition(q):
        topics.add("nutrition")
    if _wants_preparation(q):
        topics.add("preparation")
    if _wants_serving(q):
        topics.add("serving")
    return topics


def _topic_missing_in_db(topic: str, ctx: dict[str, Any]) -> bool:
    if topic == "overview":
        return not bool(ctx.get("overview"))
    if topic == "benefits":
        return not bool(ctx.get("benefits"))
    if topic == "risks":
        return not bool(ctx.get("risks"))
    if topic == "nutrition":
        # nutritional_context can be a dict; check if any key has a truthy value
        nc = ctx.get("nutritional_context") or {}
        return not any(v for v in nc.values() if v)
    if topic == "preparation":
        return not bool(ctx.get("preparation_tips"))
    if topic == "serving":
        return not bool(ctx.get("serving_suggestions"))
    # For general questions, we consider knowledge text
    if topic == "general":
        knowledge = pick_llm_knowledge_text(
            doc_text=ctx.get("doc_text"),
            doc_html=ctx.get("doc_html"),
            content_text=ctx.get("content_text"),
            content_html=ctx.get("content_html"),
            max_chars=1200,
        )
        return not bool(knowledge)
    return True


# -----------------------------
# DB-first answer builder
# -----------------------------
def _answer_from_db(ctx: dict[str, Any], topics: set[str]) -> str:
    name = ctx.get("name") or "this food"
    lines: list[str] = []

    if not topics:
        lines.append(f"Here’s what I have for **{name}** from our database:")
        if ctx.get("overview"):
            lines.append(f"- **Overview:** {ctx['overview']}")
        if ctx.get("benefits"):
            lines.append(f"- **Benefits:**\n{_format_list(ctx['benefits'])}")
        if ctx.get("risks"):
            lines.append(f"- **Risks:**\n{_format_list(ctx['risks'])}")
        if ctx.get("nutritional_context"):
            nc = ctx['nutritional_context']
            nut_lines = [f"{k.replace('_', ' ').title()}: {v}" for k, v in nc.items() if v]
            if nut_lines:
                lines.append("- **Nutritional context:**\n  " + "\n  ".join(nut_lines))
        if ctx.get("preparation_tips"):
            lines.append(f"- **Preparation tips:** {ctx['preparation_tips']}")
        if ctx.get("serving_suggestions"):
            lines.append(f"- **Serving suggestions:** {ctx['serving_suggestions']}")
        return "\n".join(lines).strip()

    if "overview" in topics and ctx.get("overview"):
        lines.append(f"**{name} overview:** {ctx['overview']}")

    if "benefits" in topics and (ctx.get("benefits") or []):
        lines.append(f"**Benefits of {name}:**\n{_format_list(ctx['benefits'])}")

    if "risks" in topics and (ctx.get("risks") or []):
        lines.append(f"**Risks / precautions for {name}:**\n{_format_list(ctx['risks'])}")

    if "nutrition" in topics and ctx.get("nutritional_context"):
        nc = ctx['nutritional_context']
        nut_lines = [f"{k.replace('_', ' ').title()}: {v}" for k, v in nc.items() if v]
        if nut_lines:
            lines.append("**Nutritional highlights:**\n" + "\n".join(nut_lines))

    if "preparation" in topics and ctx.get("preparation_tips"):
        lines.append(f"**How to prepare {name}:** {ctx['preparation_tips']}")

    if "serving" in topics and ctx.get("serving_suggestions"):
        lines.append(f"**Serving suggestions for {name}:** {ctx['serving_suggestions']}")

    return "\n\n".join([x for x in lines if _clean_text(x)]).strip()


# -----------------------------
# LLM answer (only when needed)
# -----------------------------
def _answer_with_llm(user_message: str, ctx: dict[str, Any], missing_topics: set[str]) -> str:
    name = ctx.get("name") or "this food"

    if client is None:
        missing_str = ", ".join(sorted(missing_topics)) if missing_topics else "that detail"
        return (
            f"I found **{name}** in our database, but our database doesn’t include {missing_str}, "
            "and the assistant is currently unavailable to expand beyond database info."
        )

    knowledge_text = pick_llm_knowledge_text(
        doc_text=ctx.get("doc_text"),
        doc_html=ctx.get("doc_html"),
        content_text=ctx.get("content_text"),
        content_html=ctx.get("content_html"),
        max_chars=7000,
    )

    db_facts = {
        "name": ctx.get("name"),
        "overview": ctx.get("overview"),
        "benefits": ctx.get("benefits"),
        "risks": ctx.get("risks"),
        "nutritional_context": ctx.get("nutritional_context"),
        "preparation_tips": ctx.get("preparation_tips"),
        "serving_suggestions": ctx.get("serving_suggestions"),
    }

    general_knowledge_rule = (
        "If knowledge text is empty, you MAY use general nutritional knowledge carefully."
        if ALLOW_GENERAL_KNOWLEDGE_IF_NO_DOC
        else "If knowledge text is empty, DO NOT use general knowledge; say it's not available in our saved docs."
    )

    try:
        resp = run_guarded_llm_call(
            client.chat.completions.create,
            model=LLM_MODEL,
            temperature=max(0.3, min(0.7, float(LLM_TEMPERATURE))),
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a helpful food assistant.\n"
                        "The food exists in our database.\n\n"
                        "CONTENT SOURCES (highest to lowest):\n"
                        "1) Knowledge text (doc/content)\n"
                        "2) Database facts\n\n"
                        "RULES:\n"
                        "- Prefer knowledge text for explanations/uses.\n"
                        "- Use database facts for specific fields (benefits, risks, preparation, etc.) when present.\n"
                        f"- {general_knowledge_rule}\n"
                        "- Do NOT mention internal field names like doc_text/content_text.\n"
                        "- Keep it clear, friendly, and practical.\n"
                        "- If safety (risks) is asked, highlight them and advise consulting a healthcare professional when appropriate.\n"
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"FOOD DATABASE FACTS:\n{db_facts}\n\n"
                        f"KNOWLEDGE TEXT (doc/content):\n{knowledge_text if knowledge_text else '[EMPTY]'}\n\n"
                        f"USER QUESTION:\n{user_message}\n\n"
                        f"Missing DB topics: {sorted(missing_topics)}\n\n"
                        "Write the best answer. If relevant, include DB benefits/risks/preparation."
                    ),
                },
            ],
        )
        out = (resp.choices[0].message.content or "").strip()
        if out:
            return out
    except Exception as exc:
        logger.warning("Food LLM answer failed: %s", exc)

    missing_str = ", ".join(sorted(missing_topics)) if missing_topics else "that detail"
    return f"I found **{name}** in our database, but our database doesn’t include {missing_str}."


def _final_food_answer(user_message: str, food: dict) -> str:
    ctx = _food_ctx(food)
    topics = _requested_topics(user_message)
    missing_topics = {t for t in topics if _topic_missing_in_db(t, ctx)}

    if not topics:
        knowledge = pick_llm_knowledge_text(
            doc_text=ctx.get("doc_text"),
            doc_html=ctx.get("doc_html"),
            content_text=ctx.get("content_text"),
            content_html=ctx.get("content_html"),
            max_chars=1200,
        )
        if knowledge:
            return _answer_with_llm(user_message, ctx, {"general_food_question"})
        return _answer_from_db(ctx, set())

    if not missing_topics:
        return _answer_from_db(ctx, topics)

    db_part = _answer_from_db(ctx, topics - missing_topics)
    llm_part = _answer_with_llm(user_message, ctx, missing_topics)

    if db_part and llm_part:
        return f"{db_part}\n\n{llm_part}"
    return db_part or llm_part


# -----------------------------
# Main handler
# -----------------------------
async def handle_food_flow(
    session: dict,
    user_message: str,
    turn_number: int,
    chat_turns: list,
    session_id: str = "",
) -> ChatApiResponse:
    session_manager = get_session_manager()
    session.setdefault("answers", {})

    if _RE_START_OVER.search(user_message or ""):
        case = session.get("case")
        session.clear()
        session.update(session_manager.init_session())
        session["case"] = 1 if case else None
        session["case_1_track"] = "food"
        session["state"] = "initial"

        bot_response = "Session reset. Tell me the food name you want to ask about."
        assistant_turn = ChatTurn(
            count=turn_number,
            role="assistant",
            content=bot_response,
            timestamp=datetime.now(timezone.utc),
        )
        chat_turns.append(assistant_turn)
        if session_id:
            await run_blocking_io(session_manager.save_message, session_id, "assistant", bot_response)
        return ChatNormalResponse(mode="normal", message=bot_response)

    # Lock case/track (ONLY case=1)
    session["case"] = 1
    session["case_1_track"] = "food"
    session.setdefault("state", "initial")

    food = session.get("food")
    if not (isinstance(food, dict) and _clean_text(food.get("id"))):
        food = await run_blocking_io(_search_food, user_message)
        if not food:
            msg = (
                "I couldn’t find that food in my database.\n\n"
                "Tip: you can also paste an exact food id like **food_spinach** if you have it."
            )
            assistant_turn = ChatTurn(
                count=turn_number,
                role="assistant",
                content=msg,
                timestamp=datetime.now(timezone.utc),
            )
            chat_turns.append(assistant_turn)
            if session_id:
                await run_blocking_io(session_manager.save_message, session_id, "assistant", msg)
            return ChatNormalResponse(mode="normal", message=msg)

        session["food"] = food
        session["food_id"] = food.get("id")
        session["state"] = "food"

    mentioned = await run_blocking_io(_search_food, user_message)
    if (
        mentioned
        and _clean_text(mentioned.get("id"))
        and _clean_text(mentioned.get("id")) != _clean_text(food.get("id"))
    ):
        food = mentioned
        session["food"] = food
        session["food_id"] = food.get("id")
        session["state"] = "food"

    bot_response = await run_blocking_io(_final_food_answer, user_message, food)

    assistant_turn = ChatTurn(
        count=turn_number,
        role="assistant",
        content=bot_response,
        timestamp=datetime.now(timezone.utc),
    )
    chat_turns.append(assistant_turn)

    if session_id:
        await run_blocking_io(session_manager.save_message, session_id, "assistant", bot_response)

    return ChatNormalResponse(mode="normal", message=bot_response)
