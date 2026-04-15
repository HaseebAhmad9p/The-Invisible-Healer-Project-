"""
Remedy flow (Case 1 / Track: remedy) — doc_text/doc_html approach.

Rules:
1) If remedy NOT found in dataset -> "not found" (NO LLM).
2) If remedy found:
   - If asked info exists in DB fields -> answer from DB.
   - If asked info missing -> LLM answers using:
       Primary: doc_text/doc_html (LLM fallback knowledge)
       Fallback: content_text/content_html
       Fallback: short fields
   - Optionally allow general knowledge ONLY if doc/content knowledge is empty.

UPDATED (important):
- This project uses ONLY case_type/case = 1 (or None initially).
- Track identity is stored in session["case_1_track"] = "remedy"
- We keep this flow entirely under case_1 / case_1_track.
- Improved remedy matching so "Keto Diet" can match "Ketogenic Diet" etc:
    1) rem_* id token match (e.g. rem_keto_diet)
    2) find_entity_mentions match
    3) substring fallback against name + alias lists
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


def _remedy_ctx(remedy: dict) -> dict[str, Any]:
    return {
        "id": _clean_text(remedy.get("id")),
        "name": _clean_text(remedy.get("name")),
        "category_id": _clean_text(remedy.get("category_id")),
        "action_type": _clean_text(remedy.get("action_type")) or None,
        "instructions": _clean_text(remedy.get("instructions")) or None,
        "content_text": _clean_text(remedy.get("content_text")) or None,
        "content_html": _clean_text(remedy.get("content_html")) or None,
        "doc_text": _clean_text(remedy.get("doc_text")) or None,
        "doc_html": _clean_text(remedy.get("doc_html")) or None,
        "content_json": remedy.get("content_json") if isinstance(remedy.get("content_json"), dict) else None,
        "dosage_amount": _clean_text(remedy.get("dosage_amount")) or None,
        "duration": _clean_text(remedy.get("duration")) or None,
        "warnings": [w for w in (remedy.get("warnings") or []) if _clean_text(w)],
    }


def _alias_strings(remedy: dict) -> list[str]:
    """
    Collect alias-ish strings from common fields.
    Supports list[str] and str values.
    """
    vals: list[str] = []
    for key in ("synonyms", "patient_phrases", "aliases", "keywords", "tags"):
        v = remedy.get(key)
        if isinstance(v, list):
            vals.extend([_clean_text(x) for x in v if _clean_text(x)])
        elif isinstance(v, str):
            t = _clean_text(v)
            if t:
                vals.append(t)
    return [x for x in vals if x]


def _search_remedy(user_message: str) -> dict | None:
    msg = (user_message or "").strip()
    if not msg:
        return None

    remedies = _dataset("remedies")
    if not remedies:
        logger.warning("No remedies dataset loaded.")
        return None

    msg_l = msg.lower()

    # 1) ID token match: rem_xxx
    m = re.search(r"\b(rem_[a-z0-9_]+)\b", msg_l)
    if m:
        rid = m.group(1)
        for r in remedies:
            if _clean_text(r.get("id")).lower() == rid:
                return r

    # 2) Entity mention match (your existing helper)
    matched = find_entity_mentions(
        msg,
        remedies,
        name_keys=("name", "title", "display_name"),
        alias_keys=("synonyms", "patient_phrases", "aliases", "keywords", "tags"),
    )
    if matched:
        return matched[0]

    # 3) Substring fallback: handles "Keto Diet" vs "Ketogenic Diet"
    needle = re.sub(r"\s+", " ", msg_l).strip()
    if not needle:
        return None

    best: dict | None = None
    best_score = 0

    for r in remedies:
        name = _clean_text(r.get("name") or r.get("title") or r.get("display_name")).lower()
        aliases = [a.lower() for a in _alias_strings(r)]
        haystack = [name] + aliases

        for h in haystack:
            h_norm = re.sub(r"\s+", " ", h).strip()
            if not h_norm:
                continue

            if needle == h_norm:
                return r  # perfect match

            if needle in h_norm or h_norm in needle:
                # score by overlap length; picks best partial match
                score = min(len(needle), len(h_norm))
                if score > best_score:
                    best_score = score
                    best = r

    return best


# -----------------------------
# Intent detection
# -----------------------------
def _wants_instructions(q: str) -> bool:
    return any(k in q for k in ["instructions", "how to", "how do", "how should", "use it", "do it"])


def _wants_dosage(q: str) -> bool:
    return any(k in q for k in ["dosage", "dose", "how much", "how many"])


def _wants_duration(q: str) -> bool:
    return any(k in q for k in ["duration", "how long", "days", "weeks"])


def _wants_warnings(q: str) -> bool:
    return any(k in q for k in ["warning", "warnings", "safe", "side effect", "side effects", "precaution", "risk"])


def _wants_use_case(q: str) -> bool:
    return any(k in q for k in ["what is it for", "uses", "benefit", "when to use", "when we use"])


def _requested_topics(user_message: str) -> set[str]:
    q = (user_message or "").lower()
    topics: set[str] = set()
    if _wants_instructions(q):
        topics.add("instructions")
    if _wants_dosage(q):
        topics.add("dosage")
    if _wants_duration(q):
        topics.add("duration")
    if _wants_warnings(q):
        topics.add("warnings")
    if _wants_use_case(q):
        topics.add("use_case")
    return topics


def _topic_missing_in_db(topic: str, ctx: dict[str, Any]) -> bool:
    if topic == "instructions":
        return not bool(ctx.get("instructions"))
    if topic == "dosage":
        return not bool(ctx.get("dosage_amount"))
    if topic == "duration":
        return not bool(ctx.get("duration"))
    if topic == "warnings":
        return not bool(ctx.get("warnings"))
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
    name = ctx.get("name") or "this remedy"
    lines: list[str] = []

    if not topics:
        lines.append(f"Here’s what I have for **{name}** from our database:")
        if ctx.get("action_type"):
            lines.append(f"- **Action type:** {ctx['action_type']}")
        if ctx.get("instructions"):
            lines.append(f"- **Instructions:** {ctx['instructions']}")
        if ctx.get("dosage_amount"):
            lines.append(f"- **Dosage amount:** {ctx['dosage_amount']}")
        if ctx.get("duration"):
            lines.append(f"- **Duration:** {ctx['duration']}")
        lines.append(f"- **Warnings:**\n{_format_list(ctx.get('warnings') or [])}")
        return "\n".join(lines).strip()

    if "instructions" in topics and ctx.get("instructions"):
        lines.append(f"**How to do {name}:** {ctx['instructions']}")

    if "dosage" in topics and ctx.get("dosage_amount"):
        lines.append(f"**Dosage for {name}:** {ctx['dosage_amount']}")

    if "duration" in topics and ctx.get("duration"):
        lines.append(f"**Duration:** {ctx['duration']}")

    if "warnings" in topics and (ctx.get("warnings") or []):
        lines.append(f"**Warnings:**\n{_format_list(ctx.get('warnings') or [])}")

    return "\n\n".join([x for x in lines if _clean_text(x)]).strip()


# -----------------------------
# LLM answer (only when needed)
# -----------------------------
def _answer_with_llm(user_message: str, ctx: dict[str, Any], missing_topics: set[str]) -> str:
    name = ctx.get("name") or "this remedy"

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
        "action_type": ctx.get("action_type"),
        "instructions": ctx.get("instructions"),
        "dosage_amount": ctx.get("dosage_amount"),
        "duration": ctx.get("duration"),
        "warnings": ctx.get("warnings"),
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
                        "You are a helpful remedy assistant.\n"
                        "The remedy exists in our database.\n\n"
                        "CONTENT SOURCES (highest to lowest):\n"
                        "1) Knowledge text (doc/content)\n"
                        "2) Database facts\n\n"
                        "RULES:\n"
                        "- Prefer knowledge text for explanations/uses.\n"
                        "- Use database facts for specific fields (instructions/dosage/duration/warnings) when present.\n"
                        f"- {general_knowledge_rule}\n"
                        "- Do NOT mention internal field names like doc_text/content_text.\n"
                        "- Keep it clear and friendly.\n"
                        "- Do not prescribe treatment.\n"
                        "- If safety is asked, highlight warnings and advise consulting a professional when appropriate.\n"
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"REMEDY DATABASE FACTS:\n{db_facts}\n\n"
                        f"KNOWLEDGE TEXT (doc/content):\n{knowledge_text if knowledge_text else '[EMPTY]'}\n\n"
                        f"USER QUESTION:\n{user_message}\n\n"
                        f"Missing DB topics: {sorted(missing_topics)}\n\n"
                        "Write the best answer. If relevant, include DB warnings/dosage/instructions."
                    ),
                },
            ],
        )
        out = (resp.choices[0].message.content or "").strip()
        if out:
            return out
    except Exception as exc:
        logger.warning("Remedy LLM answer failed: %s", exc)

    missing_str = ", ".join(sorted(missing_topics)) if missing_topics else "that detail"
    return f"I found **{name}** in our database, but our database doesn’t include {missing_str}."


def _final_remedy_answer(user_message: str, remedy: dict) -> str:
    ctx = _remedy_ctx(remedy)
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
            return _answer_with_llm(user_message, ctx, {"general_remedy_question"})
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
async def handle_remedy_flow(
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
        session["case_1_track"] = "remedy"
        session["state"] = "initial"

        bot_response = "Session reset. Tell me the remedy name you want to ask about."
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
    session["case_1_track"] = "remedy"
    session.setdefault("state", "initial")

    remedy = session.get("remedy")
    if not (isinstance(remedy, dict) and _clean_text(remedy.get("id"))):
        remedy = await run_blocking_io(_search_remedy, user_message)
        if not remedy:
            msg = (
                "I couldn’t find that remedy in my database.\n\n"
                "Tip: you can also paste an exact remedy id like **rem_keto_diet** if you have it."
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

        session["remedy"] = remedy
        session["remedy_id"] = remedy.get("id")
        session["state"] = "remedy"

    mentioned = await run_blocking_io(_search_remedy, user_message)
    if (
        mentioned
        and _clean_text(mentioned.get("id"))
        and _clean_text(mentioned.get("id")) != _clean_text(remedy.get("id"))
    ):
        remedy = mentioned
        session["remedy"] = remedy
        session["remedy_id"] = remedy.get("id")
        session["state"] = "remedy"

    bot_response = await run_blocking_io(_final_remedy_answer, user_message, remedy)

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
