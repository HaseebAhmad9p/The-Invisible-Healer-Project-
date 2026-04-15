"""
Product flow (Case 1 / Track: product) — UPDATED for doc_text/doc_html approach.

Rules:
1) If product is NOT found in dataset -> return "not found" (NO LLM).
2) If product IS found:
   - If user asks about fields that exist in dataset -> answer using dataset fields.
   - If requested info is missing in dataset -> use LLM, using:
       Primary: doc_text/doc_html (LLM fallback knowledge)
       Fallback: content_text/content_html
       Fallback: short fields
   - Optionally allow general knowledge ONLY if doc/content knowledge is empty.

UPDATED (important):
- This project uses ONLY case_type/case = 1 (or None initially).
- Track identity is stored in session["case_1_track"] = "product"
- We keep this flow entirely under case_1 / case_1_track.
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

# If True, LLM may use general knowledge when doc/content knowledge is empty.
# If False, LLM should only answer from provided knowledge + DB fields.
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


def _format_formulation(formulation: list[dict]) -> str:
    if not isinstance(formulation, list) or not formulation:
        return "Not available."
    out: list[str] = []
    for row in formulation:
        if not isinstance(row, dict):
            continue
        ing = _clean_text(row.get("ingredient"))
        amt = _clean_text(row.get("amount"))
        if ing and amt:
            out.append(f"{ing} — {amt}")
        elif ing:
            out.append(ing)
    return _format_list(out)


def _product_ctx(product: dict) -> dict[str, Any]:
    flags = product.get("flags") if isinstance(product.get("flags"), dict) else {}
    return {
        "id": _clean_text(product.get("id")),
        "name": _clean_text(product.get("name")),
        "category_id": _clean_text(product.get("category_id")),
        "brand": _clean_text(product.get("brand")) or None,
        "npn": _clean_text(product.get("npn")) or None,
        "recommended_dosage": _clean_text(product.get("recommended_dosage")) or None,
        "duration_of_use": _clean_text(product.get("duration_of_use")) or None,
        "directions": _clean_text(product.get("directions")) or None,
        "warnings": [w for w in (product.get("warnings") or []) if _clean_text(w)],
        "formulation": product.get("formulation") if isinstance(product.get("formulation"), list) else [],
        "content_text": _clean_text(product.get("content_text")) or None,
        "content_html": _clean_text(product.get("content_html")) or None,
        "doc_text": _clean_text(product.get("doc_text")) or None,
        "doc_html": _clean_text(product.get("doc_html")) or None,
        "content_json": product.get("content_json") if isinstance(product.get("content_json"), dict) else None,
        "flags": {
            "educational_only": bool(flags.get("educational_only")) if isinstance(flags, dict) else False,
            "rx_reference": bool(flags.get("rx_reference")) if isinstance(flags, dict) else False,
        },
    }


def _search_product(user_message: str) -> dict | None:
    msg = (user_message or "").strip()
    if not msg:
        return None
    products = _dataset("products")
    matched = find_entity_mentions(
        msg,
        products,
        name_keys=("name",),
        alias_keys=("synonyms", "patient_phrases", "aliases"),
    )
    return matched[0] if matched else None


# -----------------------------
# Intent detection
# -----------------------------
def _wants_brand(q: str) -> bool:
    return any(k in q for k in ["brand", "company", "manufacturer", "made by"])


def _wants_npn(q: str) -> bool:
    return any(k in q for k in ["npn", "product number", "license", "licence"])


def _wants_dosage(q: str) -> bool:
    return any(k in q for k in ["dosage", "dose", "how much", "how many", "take", "caps", "tablet", "pill"])


def _wants_duration(q: str) -> bool:
    return any(k in q for k in ["duration", "how long", "days", "weeks", "consult"])


def _wants_directions(q: str) -> bool:
    return any(k in q for k in ["direction", "directions", "how to use", "how do i use", "use it"])


def _wants_warnings(q: str) -> bool:
    return any(k in q for k in ["warning", "warnings", "side effect", "side effects", "safe", "precaution", "risk"])


def _wants_ingredients(q: str) -> bool:
    return any(k in q for k in ["ingredient", "ingredients", "formulation", "contains", "what is in"])


def _wants_use_case(q: str) -> bool:
    return any(
        k in q
        for k in [
            "what is it for",
            "what is this for",
            "use for",
            "uses",
            "benefit",
            "when to use",
            "when we use",
        ]
    )


def _requested_topics(user_message: str) -> set[str]:
    q = (user_message or "").lower()
    topics: set[str] = set()
    if _wants_brand(q):
        topics.add("brand")
    if _wants_npn(q):
        topics.add("npn")
    if _wants_dosage(q):
        topics.add("dosage")
    if _wants_duration(q):
        topics.add("duration")
    if _wants_directions(q):
        topics.add("directions")
    if _wants_warnings(q):
        topics.add("warnings")
    if _wants_ingredients(q):
        topics.add("ingredients")
    if _wants_use_case(q):
        topics.add("use_case")
    return topics


def _topic_missing_in_db(topic: str, ctx: dict[str, Any]) -> bool:
    if topic == "brand":
        return not bool(ctx.get("brand"))
    if topic == "npn":
        return not bool(ctx.get("npn"))
    if topic == "dosage":
        return not bool(ctx.get("recommended_dosage"))
    if topic == "duration":
        return not bool(ctx.get("duration_of_use"))
    if topic == "directions":
        d = _clean_text(ctx.get("directions"))
        return not d or d.lower() in {"n/a", "na", "none"}
    if topic == "warnings":
        return not bool(ctx.get("warnings"))
    if topic == "ingredients":
        return not bool(ctx.get("formulation"))
    if topic == "use_case":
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
    name = ctx.get("name") or "this product"
    lines: list[str] = []

    if not topics:
        lines.append(f"Here’s what I have for **{name}** from our database:")
        if ctx.get("brand"):
            lines.append(f"- **Brand:** {ctx['brand']}")
        if ctx.get("npn"):
            lines.append(f"- **NPN:** {ctx['npn']}")
        if ctx.get("recommended_dosage"):
            lines.append(f"- **Recommended dosage:** {ctx['recommended_dosage']}")
        if ctx.get("duration_of_use"):
            lines.append(f"- **Duration of use:** {ctx['duration_of_use']}")
        if ctx.get("directions"):
            lines.append(f"- **Directions:** {ctx['directions']}")
        lines.append(f"- **Warnings:**\n{_format_list(ctx.get('warnings') or [])}")
        lines.append(f"- **Formulation:**\n{_format_formulation(ctx.get('formulation') or [])}")
        return "\n".join(lines).strip()

    if "dosage" in topics and ctx.get("recommended_dosage"):
        lines.append(f"**Dosage for {name}:** {ctx['recommended_dosage']}")

    if "duration" in topics and ctx.get("duration_of_use"):
        lines.append(f"**Duration of use:** {ctx['duration_of_use']}")

    if "directions" in topics:
        d = _clean_text(ctx.get("directions"))
        if d and d.lower() not in {"n/a", "na", "none"}:
            lines.append(f"**Directions:** {d}")

    if "warnings" in topics and (ctx.get("warnings") or []):
        lines.append(f"**Warnings:**\n{_format_list(ctx.get('warnings') or [])}")

    if "ingredients" in topics and (ctx.get("formulation") or []):
        lines.append(f"**Ingredients / formulation:**\n{_format_formulation(ctx.get('formulation') or [])}")

    if "brand" in topics and ctx.get("brand"):
        lines.append(f"**Brand:** {ctx['brand']}")

    if "npn" in topics and ctx.get("npn"):
        lines.append(f"**NPN:** {ctx['npn']}")

    return "\n\n".join([x for x in lines if _clean_text(x)]).strip()


# -----------------------------
# LLM answer (only when needed)
# -----------------------------
def _answer_with_llm(user_message: str, ctx: dict[str, Any], missing_topics: set[str]) -> str:
    name = ctx.get("name") or "this product"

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
        "brand": ctx.get("brand"),
        "npn": ctx.get("npn"),
        "recommended_dosage": ctx.get("recommended_dosage"),
        "duration_of_use": ctx.get("duration_of_use"),
        "directions": ctx.get("directions"),
        "warnings": ctx.get("warnings"),
        "formulation": ctx.get("formulation"),
        "flags": ctx.get("flags"),
    }

    general_knowledge_rule = (
        "If knowledge text is empty, you MAY use general knowledge carefully."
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
                        "You are a helpful product assistant.\n"
                        "The product exists in our database.\n\n"
                        "CONTENT SOURCES (highest to lowest):\n"
                        "1) Knowledge text (doc/content)\n"
                        "2) Database facts\n\n"
                        "RULES:\n"
                        "- Prefer knowledge text for explanations/uses.\n"
                        "- Use database facts for specific fields (dosage, warnings, ingredients, brand, NPN) when present.\n"
                        f"- {general_knowledge_rule}\n"
                        "- Do NOT mention internal field names like doc_text/content_text.\n"
                        "- Keep it clear, friendly, and practical.\n"
                        "- Do not prescribe or recommend treatment.\n"
                        "- If safety is asked, highlight warnings and advise consulting a professional when appropriate.\n"
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"PRODUCT DATABASE FACTS:\n{db_facts}\n\n"
                        f"KNOWLEDGE TEXT (doc/content):\n{knowledge_text if knowledge_text else '[EMPTY]'}\n\n"
                        f"USER QUESTION:\n{user_message}\n\n"
                        f"Missing DB topics: {sorted(missing_topics)}\n\n"
                        "Write the best answer. If relevant, include DB dosage/warnings."
                    ),
                },
            ],
        )
        out = (resp.choices[0].message.content or "").strip()
        if out:
            return out
    except Exception as exc:
        logger.warning("Product LLM answer failed: %s", exc)

    missing_str = ", ".join(sorted(missing_topics)) if missing_topics else "that detail"
    return (
        f"I found **{name}** in our database, but our database doesn’t include {missing_str}. "
        "Please ask about dosage, warnings, ingredients, or other saved fields."
    )


def _final_product_answer(user_message: str, product: dict) -> str:
    ctx = _product_ctx(product)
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
            return _answer_with_llm(user_message, ctx, {"general_product_question"})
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
async def handle_product_flow(
    session: dict,
    user_message: str,
    turn_number: int,
    chat_turns: list,
    session_id: str = "",
) -> ChatApiResponse:
    session_manager = get_session_manager()
    session.setdefault("answers", {})

    if _RE_START_OVER.search(user_message or ""):
        # keep case locked to 1 if it was already set, else None
        case = session.get("case")
        session.clear()
        session.update(session_manager.init_session())
        session["case"] = 1 if case else None
        session["case_1_track"] = "product"
        session["state"] = "initial"

        bot_response = "Session reset. Tell me the product name you want to ask about."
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
    session["case_1_track"] = "product"
    session.setdefault("state", "initial")

    # Resolve product: either from session or from message
    product = session.get("product")
    if not (isinstance(product, dict) and _clean_text(product.get("id"))):
        product = await run_blocking_io(_search_product, user_message)
        if not product:
            msg = (
                "I couldn’t find that product in my database.\n\n"
                "Please check the spelling and try again (example: “Blood Sugar Balance”)."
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

        session["product"] = product
        session["product_id"] = product.get("id")
        session["state"] = "product"

    # If user mentions a different product, switch to it
    mentioned = await run_blocking_io(_search_product, user_message)
    if (
        mentioned
        and _clean_text(mentioned.get("id"))
        and _clean_text(mentioned.get("id")) != _clean_text(product.get("id"))
    ):
        product = mentioned
        session["product"] = product
        session["product_id"] = product.get("id")
        session["state"] = "product"

    bot_response = await run_blocking_io(_final_product_answer, user_message, product)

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
