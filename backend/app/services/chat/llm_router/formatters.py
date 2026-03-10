# backend/app/services/chat/llm_router/formatters.py
"""
Response formatters for LLM router. Formats fetched data with minimal
connecting phrases and markdown citations.

Updated to align with NEW Follow-Up Routing Plan routes:
- health_issue_overview
- health_issue_detailed_overview
- hi_symptoms_overview
- hi_symptom_relationship
- hi_symptom_product_relationship
- hi_symptom_product_ingredient_docs
- hi_product_relationship
- hi_product_ingredient_docs
- hi_remedy_relationship
- hi_remedy_instructions

Foods (NEW plan):
- hi_foods_overview                 (main: include + avoid)
- hi_food_include_overview          (sub: include only)
- hi_food_avoid_overview            (sub: avoid only)
- hi_food_relationship              (sub: why this food is beneficial/avoided)

Backwards compatibility:
- legacy routes are normalized via normalize_route_name()
- legacy food route 'food_recommendations' still formats

Notes:
- We keep responses mostly “as-is” from admin docs (no heavy rephrasing).
"""

from __future__ import annotations

import json
import os
import re

from .routes import normalize_route_name
from .utils import clean_doc_text

# -----------------------------------------------------------------------------
# Heuristics
# -----------------------------------------------------------------------------
_RE_DETAIL_REQUEST = re.compile(
    r"\b(detail|detailed|explain|why|how|mechanism|more info|tell me more|in detail|again|all|each)\b",
    re.IGNORECASE,
)
_RE_CONDITION_WORDS = re.compile(
    r"\b(condition|disease|diabetes|health issue|my issue|my disease|my condition|cure)\b",
    re.IGNORECASE,
)
_RE_TRIVIAL_CONTEXT = re.compile(
    r"^(yes|no|y|n|true|false|ok|okay|confirm|confirmed|_?yes_?|_?no_?)$",
    re.IGNORECASE,
)
_RE_RECOMMENDATION_INTENT = re.compile(
    r"\b("
    r"recommend(?:ed)?|"
    r"what product|which product|"
    r"what should i use|what do i use|"
    r"which one should i use|which one do i use|"
    r"what did you recommend|"
    r"product.*for"
    r")\b",
    re.IGNORECASE,
)
_RE_EXPLANATION_INTENT = re.compile(
    r"\b(why|how|mechanism|explain|details?|tell me more|in detail)\b",
    re.IGNORECASE,
)

FULL_DOC_RESPONSES = os.getenv("FOLLOWUP_FULL_DOC_RESPONSES", "true").lower() == "true"


# -----------------------------------------------------------------------------
# Public entry
# -----------------------------------------------------------------------------
def format_response(route: str, data: dict, user_question: str, session_context: dict) -> str:
    """
    Format the fetched data into a response.

    The data is already in layman terms from the admin - we just need to:
    1. Extract the relevant doc/chunk
    2. Add a SHORT connecting phrase
    3. Present the data as-is (no heavy rephrasing)
    """
    if not data.get("success"):
        return data.get("error", "I couldn't find that information.")

    route = normalize_route_name(route)
    route_data = data.get("data", {})

    return _basic_format(route, route_data, user_question, session_context or {})


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def _md_link(label: str, path: str | None) -> str:
    """Create a markdown link if path is provided."""
    if not label:
        return ""
    label = str(label).strip()
    label = re.sub(r"^\*{1,3}(.+?)\*{1,3}$", r"\1", label)
    label = re.sub(r"^_{1,3}(.+?)_{1,3}$", r"\1", label)
    if path:
        return f"[{label}]({path})"
    return label


def _source_line(sources: list[str]) -> str:
    """Create a source citation line from valid sources."""
    valid = [src for src in sources if src]
    if not valid:
        return ""
    return f"Source: {', '.join(valid)}"


def _is_detail_request(user_question: str, session_context: dict) -> bool:
    params = (session_context or {}).get("current_route_params") or {}
    if params.get("response_depth") == "deep":
        return True
    return bool(_RE_DETAIL_REQUEST.search(user_question or ""))


def _asks_condition_context(user_question: str, session_context: dict) -> bool:
    params = (session_context or {}).get("current_route_params") or {}
    if params.get("include_disease_context"):
        return True
    if _RE_CONDITION_WORDS.search(user_question or ""):
        return True
    health_issue_name = (session_context or {}).get("health_issue_name", "")
    if health_issue_name and health_issue_name.lower() in (user_question or "").lower():
        return True
    return False


def _truncate_preserving_words(text: str, max_chars: int) -> str:
    text = (text or "").strip()
    if FULL_DOC_RESPONSES:
        return text
    if not text or len(text) <= max_chars:
        return text
    cut = text[:max_chars].rstrip()
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return f"{cut}..."


def _doc_excerpt(value: str, max_chars: int, max_paragraphs: int = 3) -> str:
    """
    Prefer raw source text with light trimming, instead of summarizing/rephrasing.
    """
    cleaned = clean_doc_text(value)
    if not cleaned:
        return ""
    if FULL_DOC_RESPONSES:
        return cleaned
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", cleaned) if p.strip()]
    if not paragraphs:
        return _truncate_preserving_words(cleaned, max_chars)
    excerpt = "\n\n".join(paragraphs[:max_paragraphs])
    return _truncate_preserving_words(excerpt, max_chars)


def _normalize_user_context(value: str) -> str:
    """Normalize symptom user_context and suppress trivial yes/no confirmations."""
    if value is None:
        return ""
    cleaned = str(value).strip()
    cleaned = re.sub(r"[*_`]+", "", cleaned).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned:
        return ""
    if _RE_TRIVIAL_CONTEXT.match(cleaned):
        return ""
    return cleaned


def _is_recommendation_intent(user_question: str) -> bool:
    q = (user_question or "").strip()
    if not q:
        return False
    return bool(_RE_RECOMMENDATION_INTENT.search(q)) and not bool(_RE_EXPLANATION_INTENT.search(q))


def _question_style(user_question: str) -> str:
    q = (user_question or "").strip().lower()
    if not q:
        return "neutral"
    if q.startswith("why"):
        return "why"
    if q.startswith("how"):
        return "how"
    if q.startswith("what") or q.startswith("which"):
        return "what"
    if q.startswith("can") or q.startswith("does") or q.startswith("do ") or q.startswith("is "):
        return "check"
    return "neutral"


def _adaptive_intro(user_question: str, *, why: str, how: str, what: str, check: str, neutral: str) -> str:
    style = _question_style(user_question)
    if style == "why":
        return why
    if style == "how":
        return how
    if style == "what":
        return what
    if style == "check":
        return check
    return neutral


def _pick_food_bucket(
    user_question: str,
    params: dict,
    include_count: int,
    avoid_count: int,
) -> str:
    """
    Decide which bucket to show based on:
    - explicit params.include_or_avoid (include|avoid)
    - user question keywords
    - fallback: both
    """
    include_or_avoid = (params or {}).get("include_or_avoid")
    if include_or_avoid in {"include", "avoid"}:
        return include_or_avoid

    q = (user_question or "").lower()
    wants_avoid = bool(re.search(r"\b(avoid|not eat|don'?t eat|limit|stop eating|restricted)\b", q))
    wants_include = bool(re.search(r"\b(eat|include|add|recommended|good foods?|safe foods?)\b", q))

    if wants_avoid and not wants_include:
        return "avoid"
    if wants_include and not wants_avoid:
        return "include"

    # if one bucket empty, prefer the non-empty bucket
    if include_count and not avoid_count:
        return "include"
    if avoid_count and not include_count:
        return "avoid"

    return "both"


# -----------------------------------------------------------------------------
# Main formatter
# -----------------------------------------------------------------------------
def _basic_format(route: str, data: dict, user_question: str, session_context: dict) -> str:
    """
    Format data with minimal connecting phrases and citations.

    Expectation: fetchers return route-specific shapes. This file only formats.
    """

    # -------------------------------------------------------------------------
    # Baseline lists (kept; fetchers may still emit)
    # -------------------------------------------------------------------------
    if route == "baseline_products":
        products = data.get("products", [])
        if not products:
            return "No baseline products found for this condition."
        condition_name = data.get("health_issue_name") or data.get("condition_name") or "this condition"
        intro = _adaptive_intro(
            user_question,
            why=f"You asked why these products are recommended for {condition_name}.",
            how=f"You asked how product recommendations are set for {condition_name}. Here is the list:",
            what=f"You asked what products to use for {condition_name}.",
            check=f"You asked whether there are recommended products for {condition_name}.",
            neutral=f"For {condition_name}, these are the recommended products:",
        )
        lines = [intro]
        for p in products:
            pid = p.get("id", "")
            name = p.get("name", "")
            dosage = p.get("dosage", "See package for dosage")
            lines.append(f"• {_md_link(name, f'/products/{pid}' if pid else None)} - {dosage}")
        return "\n".join(lines)

    if route == "baseline_remedies":
        remedies = data.get("remedies", [])
        if not remedies:
            return "No baseline remedies found for this condition."
        condition_name = data.get("health_issue_name") or data.get("condition_name") or "this condition"
        intro = _adaptive_intro(
            user_question,
            why=f"You asked why these remedies are used for {condition_name}.",
            how=f"You asked how remedies can support {condition_name}. Here is the list:",
            what=f"You asked what remedies can help with {condition_name}.",
            check=f"You asked whether there are remedies for {condition_name}.",
            neutral=f"For {condition_name}, these home remedies can help:",
        )
        lines = [intro]
        for r in remedies:
            rid = r.get("id", "")
            name = r.get("name", "")
            line = f"• {_md_link(name, f'/remedies/{rid}' if rid else None)}"
            if r.get("instructions"):
                line += f" - {r.get('instructions')}"
            lines.append(line)
        return "\n".join(lines)

    # -------------------------------------------------------------------------
    # 1) Health Issue Overview (main)
    # -------------------------------------------------------------------------
    if route in {"health_issue_overview", "condition_overview"}:
        name = data.get("name") or data.get("health_issue_name") or "your condition"
        hid = data.get("id") or data.get("health_issue_id")
        overview = data.get("overview") or data.get("basic_overview")
        content = (
            data.get("content")
            or data.get("detailed_overview")
            or data.get("content_text")
            or data.get("content_html")
        )
        detail_mode = _is_detail_request(user_question, session_context)

        source_line = _source_line([_md_link(name, f"/health-issues/{hid}" if hid else None)])
        intro = _adaptive_intro(
            user_question,
            why=f"You asked why {name} happens.",
            how=f"You asked how {name} works in the body.",
            what=f"Here is an overview of {name}.",
            check=f"About {name}:",
            neutral=f"Overview of {name}:",
        )

        parts: list[str] = [intro]
        if overview:
            parts.append(_doc_excerpt(overview, max_chars=1000 if detail_mode else 620, max_paragraphs=2))
        if content and detail_mode:
            parts.append("Detailed overview:\n" + _doc_excerpt(content, max_chars=2400, max_paragraphs=6))
        if source_line:
            parts.append(source_line)
        return "\n\n".join([p for p in parts if p]).strip()

    # -------------------------------------------------------------------------
    # 2) Health Issue Detailed Overview (main)
    # -------------------------------------------------------------------------
    if route == "health_issue_detailed_overview":
        name = data.get("name") or data.get("health_issue_name") or "your condition"
        hid = data.get("id") or data.get("health_issue_id")
        overview = data.get("overview") or data.get("basic_overview")
        content = (
            data.get("content")
            or data.get("content_text")
            or data.get("content_html")
            or data.get("detailed_overview")
        )

        source_line = _source_line([_md_link(name, f"/health-issues/{hid}" if hid else None)])
        intro = _adaptive_intro(
            user_question,
            why=f"You asked for the deeper reasons behind {name}.",
            how=f"You asked for a deeper explanation of {name}.",
            what=f"Here is a detailed overview of {name}.",
            check=f"Details about {name}:",
            neutral=f"Detailed overview of {name}:",
        )

        parts: list[str] = [intro]
        if overview:
            parts.append(_doc_excerpt(overview, max_chars=800, max_paragraphs=2))
        if content:
            parts.append(_doc_excerpt(content, max_chars=3200, max_paragraphs=10))
        if source_line:
            parts.append(source_line)
        return "\n\n".join([p for p in parts if p]).strip()

    # -------------------------------------------------------------------------
    # 3) Health Issue <-> Symptoms (main): hi_symptoms_overview
    # -------------------------------------------------------------------------
    if route == "hi_symptoms_overview":
        condition_name = data.get("health_issue_name") or data.get("condition_name") or "this condition"
        condition_id = data.get("health_issue_id") or data.get("condition_id")
        symptoms = data.get("symptoms", []) or data.get("related_symptoms", [])
        if not symptoms:
            return f"I don't have a symptom list for {condition_name} yet."

        detail_mode = _is_detail_request(user_question, session_context)

        intro = _adaptive_intro(
            user_question,
            why=f"You asked why symptoms show up in {condition_name}. Here are the common ones:",
            how=f"You asked how symptoms relate to {condition_name}. Here are the main ones:",
            what=f"Here are symptoms commonly linked to {condition_name}:",
            check=f"Symptoms related to {condition_name}:",
            neutral=f"Symptoms related to {condition_name}:",
        )

        lines = [intro]
        limit = 18 if detail_mode else 10
        for s in symptoms[:limit]:
            sid = s.get("id") or s.get("symptom_id")
            sname = s.get("name") or s.get("symptom_name")
            hallmark = s.get("is_hallmark")
            typical = s.get("typical")
            weight = s.get("weight")
            meta_bits = []
            if hallmark:
                meta_bits.append("hallmark")
            if typical:
                meta_bits.append(str(typical).replace("_", " "))
            if weight is not None:
                try:
                    meta_bits.append(f"relevance {float(weight):.2f}")
                except Exception:
                    pass
            meta = f" ({', '.join(meta_bits)})" if meta_bits else ""
            lines.append(f"• {_md_link(sname, f'/symptoms/{sid}' if sid else None)}{meta}")

            if detail_mode:
                doc = s.get("relationship_doc") or s.get("doc_hi_sym_text") or s.get("doc_hi_sym_html")
                doc_excerpt = _doc_excerpt(doc, max_chars=320, max_paragraphs=1)
                if doc_excerpt:
                    lines.append(f"  {doc_excerpt}")

        src = _source_line([_md_link(condition_name, f"/health-issues/{condition_id}#symptoms" if condition_id else None)])
        if src:
            lines.append(f"\n{src}")
        return "\n".join([l for l in lines if l]).strip()

    # -------------------------------------------------------------------------
    # 3.i HI <-> Symptom Relational Overview
    # -------------------------------------------------------------------------
    if route in {"hi_symptom_relationship", "symptom_disease_relationship"}:
        name = data.get("symptom_name") or data.get("name")
        symptom_id = data.get("symptom_id") or data.get("id")
        condition = data.get("health_issue_name") or data.get("condition_name")
        condition_id = data.get("health_issue_id") or data.get("condition_id")
        doc = data.get("relationship_doc") or data.get("doc_hi_sym_text") or data.get("doc_hi_sym_html")
        overview = data.get("symptom_overview") or data.get("overview")

        detail_mode = _is_detail_request(user_question, session_context)

        symptom_link = _md_link(name, f"/symptoms/{symptom_id}" if symptom_id else None)
        condition_link = _md_link(condition, f"/health-issues/{condition_id}" if condition_id else None)
        source_line = _source_line([symptom_link, condition_link])

        intro = _adaptive_intro(
            user_question,
            why=f"You asked why {symptom_link} is linked with {condition_link or condition}.",
            how=f"You asked how {symptom_link} is connected to {condition_link or condition}.",
            what=f"Here is how {symptom_link} relates to {condition_link or condition}:",
            check=f"About {symptom_link} and {condition_link or condition}:",
            neutral=f"{symptom_link} linked with {condition_link or condition}:",
        )

        if doc:
            body = _doc_excerpt(doc, max_chars=2000 if detail_mode else 1100, max_paragraphs=6 if detail_mode else 3)
            parts = [intro, body]
            if source_line:
                parts.append(source_line)
            return "\n\n".join([p for p in parts if p]).strip()

        if overview:
            overview_text = _doc_excerpt(overview, max_chars=900 if detail_mode else 520, max_paragraphs=2)
            parts = [intro, overview_text]
            if source_line:
                parts.append(source_line)
            return "\n\n".join([p for p in parts if p]).strip()

        return f"{intro}\n\n{source_line}".strip()

    # -------------------------------------------------------------------------
    # 3.ii HI <-> Symptom -> Product Relational Overview
    # -------------------------------------------------------------------------
    if route in {
        "hi_symptom_product_relationship",
        "symptom_product_direct",
        "hi_symptom_rec_products",
        "product_symptom_relationship",
    }:
        # Multiple product disambiguation
        if data.get("multiple_products"):
            products = data.get("products", [])
            symptom = data.get("symptom_name") or "that symptom"
            lines = [f"There are multiple products that can help with **{symptom}**. Which one do you mean?\n"]
            for p in products:
                name = p.get("name")
                pid = p.get("id")
                link = f"/products/{pid}" if pid else None
                dose = p.get("dosage")
                line = f"• {_md_link(name, link)}"
                if dose:
                    line += f" — dose: {dose}"
                lines.append(line)
            lines.append("\nAsk by product name, or click one above.")
            return "\n".join(lines)

        product = data.get("product_name")
        product_id = data.get("product_id")
        symptom = data.get("symptom_name")
        symptom_id = data.get("symptom_id")
        condition_name = data.get("health_issue_name")
        condition_id = data.get("health_issue_id")
        detail_mode = _is_detail_request(user_question, session_context)
        include_condition_context = _asks_condition_context(user_question, session_context)

        source_line = _source_line(
            [
                _md_link(product, f"/products/{product_id}" if product_id else None),
                _md_link(symptom, f"/symptoms/{symptom_id}" if symptom_id else None),
                _md_link(condition_name, f"/health-issues/{condition_id}" if condition_id else None),
            ]
        )

        if _is_recommendation_intent(user_question):
            lines = [
                f"For **{symptom}** in **{condition_name}**, I recommended {_md_link(product, f'/products/{product_id}' if product_id else None)}."
            ]
            dosage = data.get("dosage")
            if dosage:
                lines.append(f"Recommended dose for this symptom: {dosage}")
            if source_line:
                lines.append(source_line)
            return "\n\n".join([line for line in lines if line]).strip()

        intro = _adaptive_intro(
            user_question,
            why=f"You asked why **{product}** helps with **{symptom}**.",
            how=f"You asked how **{product}** helps with **{symptom}**.",
            what=f"Here is what **{product}** does for **{symptom}**:",
            check=f"About **{product}** for **{symptom}**:",
            neutral=f"For **{symptom}**, **{product}**:",
        )

        parts: list[str] = [intro]

        symptom_doc = _doc_excerpt(
            data.get("symptom_specific_doc") or data.get("relationship_doc"),
            max_chars=2000 if detail_mode else 1100,
            max_paragraphs=6 if detail_mode else 3,
        )
        if symptom_doc:
            parts.append(symptom_doc)

        dosage = data.get("dosage")
        if dosage:
            parts.append(f"Recommended dose for this symptom: {dosage}")

        # Optional ingredient snippets for symptom context
        ingredients = data.get("ingredient_benefits_for_symptom") or data.get("ingredient_benefits") or []
        if ingredients:
            parts.append("Ingredient support (symptom context):")
            for ing in ingredients[: (10 if detail_mode else 4)]:
                ing_name = (ing.get("ingredient") or "").strip()
                benefit = _doc_excerpt(
                    ing.get("benefit_for_symptom") or ing.get("brief_benefit") or ing.get("benefit"),
                    max_chars=360 if detail_mode else 220,
                    max_paragraphs=1,
                )
                if ing_name and benefit:
                    parts.append(f"• {ing_name} — {benefit}")

        if include_condition_context:
            continuation = _doc_excerpt(
                data.get("general_relationship") or data.get("condition_continuation_doc"),
                max_chars=2000 if detail_mode else 1100,
                max_paragraphs=6 if detail_mode else 3,
            )
            if continuation:
                parts.append(f"How this continues to **{condition_name}**:\n{continuation}")

        if source_line:
            parts.append(source_line)

        return "\n\n".join([p for p in parts if p]).strip()

    # -------------------------------------------------------------------------
    # 3.iii HI <-> Symptom -> Product -> Ingredient docs (per ingredient)
    # -------------------------------------------------------------------------
    if route == "hi_symptom_product_ingredient_docs":
        ingredient = data.get("ingredient_name") or data.get("ingredient")
        amount = data.get("amount")
        doc = data.get("benefit_doc") or data.get("doc_text") or data.get("doc_html") or data.get("ingredient_doc")
        product = data.get("product_name")
        product_id = data.get("product_id")
        symptom = data.get("symptom_name")
        symptom_id = data.get("symptom_id")
        condition = data.get("health_issue_name")
        condition_id = data.get("health_issue_id")

        detail_mode = _is_detail_request(user_question, session_context)

        amount_str = f" ({amount})" if amount else ""
        product_link = _md_link(product, f"/products/{product_id}" if product_id else None)
        symptom_link = _md_link(symptom, f"/symptoms/{symptom_id}" if symptom_id else None)
        condition_link = _md_link(condition, f"/health-issues/{condition_id}" if condition_id else None)
        source_line = _source_line([product_link, symptom_link, condition_link])

        intro = _adaptive_intro(
            user_question,
            why=f"You asked why **{ingredient}** helps for **{symptom_link or symptom}** in **{condition_link or condition}**.",
            how=f"You asked how **{ingredient}** works for **{symptom_link or symptom}** in **{condition_link or condition}**.",
            what=f"Here is what **{ingredient}{amount_str}** does (symptom context):",
            check=f"About **{ingredient}{amount_str}** for **{symptom_link or symptom}**:",
            neutral=f"**{ingredient}{amount_str}** (symptom context):",
        )

        body = _doc_excerpt(doc, max_chars=2400 if detail_mode else 1200, max_paragraphs=8 if detail_mode else 3)
        parts = [intro]
        if body:
            parts.append(body)
        if source_line:
            parts.append(source_line)
        return "\n\n".join([p for p in parts if p]).strip()

    # -------------------------------------------------------------------------
    # 4.i HI <-> Product Relational Overview (main)
    # -------------------------------------------------------------------------
    if route in {"hi_product_relationship", "hi_product_formulation", "product_disease_relationship"}:
        product = data.get("product_name") or data.get("name")
        product_id = data.get("product_id") or data.get("id")
        condition = data.get("health_issue_name") or data.get("condition_name")
        condition_id = data.get("health_issue_id") or data.get("condition_id")
        doc = data.get("relationship_doc") or data.get("doc_text") or data.get("doc_html")
        product_overview = data.get("product_overview") or data.get("overview")
        detail_mode = _is_detail_request(user_question, session_context)

        product_link = _md_link(product, f"/products/{product_id}" if product_id else None)
        condition_link = _md_link(condition, f"/health-issues/{condition_id}" if condition_id else None)
        source_line = _source_line([product_link, condition_link])

        if _is_recommendation_intent(user_question):
            lines = [f"For {condition_link or condition}, I recommended {product_link}."]
            if source_line:
                lines.append(source_line)
            return "\n\n".join([line for line in lines if line]).strip()

        intro = _adaptive_intro(
            user_question,
            why=f"You asked why {product_link} is recommended for {condition_link or condition}.",
            how=f"You asked how {product_link} helps in {condition_link or condition}.",
            what=f"Here is what {product_link} does for {condition_link or condition}:",
            check=f"About {product_link} for {condition_link or condition}:",
            neutral=f"{product_link} for {condition_link or condition}:",
        )

        parts: list[str] = [intro]

        main_doc = _doc_excerpt(doc, max_chars=2400 if detail_mode else 1100, max_paragraphs=8 if detail_mode else 3)
        if main_doc:
            parts.append(main_doc)
        else:
            ov = _doc_excerpt(
                product_overview,
                max_chars=1400 if detail_mode else 700,
                max_paragraphs=4 if detail_mode else 2,
            )
            if ov:
                parts.append(ov)

        # Optional ingredient snippets
        ingredients = data.get("ingredient_benefits") or data.get("ingredient_chunks") or []
        if ingredients:
            parts.append("Ingredient support:")
            for ing in ingredients[: (10 if detail_mode else 4)]:
                ing_name = (ing.get("ingredient") or "").strip()
                benefit = _doc_excerpt(
                    ing.get("benefit") or ing.get("doc_text") or ing.get("doc_html"),
                    max_chars=360 if detail_mode else 220,
                    max_paragraphs=1,
                )
                if ing_name and benefit:
                    parts.append(f"• {ing_name} — {benefit}")

        if source_line:
            parts.append(source_line)
        return "\n\n".join([p for p in parts if p]).strip()

    # -------------------------------------------------------------------------
    # 4.ii HI <-> Product -> Ingredient docs (per ingredient)
    # -------------------------------------------------------------------------
    if route == "hi_product_ingredient_docs":
        ingredient = data.get("ingredient_name") or data.get("ingredient")
        amount = data.get("amount")
        doc = data.get("benefit_doc") or data.get("doc_text") or data.get("doc_html") or data.get("ingredient_doc")
        product = data.get("product_name")
        product_id = data.get("product_id")
        condition = data.get("health_issue_name")
        condition_id = data.get("health_issue_id")
        symptom = data.get("symptom_name")
        symptom_id = data.get("symptom_id")

        detail_mode = _is_detail_request(user_question, session_context)

        amount_str = f" ({amount})" if amount else ""
        product_link = _md_link(product, f"/products/{product_id}" if product_id else None)
        condition_link = _md_link(condition, f"/health-issues/{condition_id}" if condition_id else None)
        symptom_link = _md_link(symptom, f"/symptoms/{symptom_id}" if symptom_id else None) if symptom else ""

        sources = [product_link, condition_link]
        if symptom_link:
            sources.insert(1, symptom_link)
        source_line = _source_line([s for s in sources if s])

        intro = _adaptive_intro(
            user_question,
            why=f"You asked why **{ingredient}** matters in {product_link}.",
            how=f"You asked how **{ingredient}** works in {product_link}.",
            what=f"Here is what **{ingredient}{amount_str}** does in {product_link}:",
            check=f"About **{ingredient}{amount_str}** in {product_link}:",
            neutral=f"**{ingredient}{amount_str}** in {product_link}:",
        )

        body = _doc_excerpt(doc, max_chars=2400 if detail_mode else 1200, max_paragraphs=8 if detail_mode else 3)
        parts = [intro]
        if body:
            parts.append(body)
        if source_line:
            parts.append(source_line)
        return "\n\n".join([p for p in parts if p]).strip()

    # -------------------------------------------------------------------------
    # Product details (kept)
    # -------------------------------------------------------------------------
    if route == "product_details":
        if data.get("multiple_products"):
            products = data.get("products", [])
            lines = ["There are multiple baseline products. Which one do you mean?"]
            for p in products:
                pid = p.get("id", "")
                lines.append(f"• [{p.get('name')}](/products/{pid})")
            return "\n".join(lines)

        name = data.get("name") or data.get("product_name")
        product_id = data.get("id") or data.get("product_id")
        product_link = _md_link(name, f"/products/{product_id}" if product_id else None)

        parts = [f"Here are the details for {product_link}:"]
        if data.get("dosage"):
            parts.append(f"**Dosage:** {data.get('dosage')}")
            if data.get("symptom_name"):
                parts.append(f"**Dosage context:** for symptom **{data.get('symptom_name')}**")
        if data.get("directions"):
            parts.append(f"**Directions:** {data.get('directions')}")
        if data.get("duration"):
            parts.append(f"**Duration:** {data.get('duration')}")
        if data.get("warnings"):
            parts.append(f"**Warnings:** {data.get('warnings')}")
        src = _source_line([_md_link(name, f"/products/{product_id}" if product_id else None)])
        if src:
            parts.append(src)
        return "\n".join([p for p in parts if p]).strip()

    if route == "product_ingredients_list":
        if data.get("multiple_products"):
            products = data.get("products", [])
            lines = ["There are multiple baseline products. Which one do you mean?"]
            for p in products:
                pid = p.get("id", "")
                lines.append(f"• [{p.get('name')}](/products/{pid})")
            return "\n".join(lines)

        product_name = data.get("product_name") or data.get("name")
        product_id = data.get("product_id") or data.get("id")
        detail_mode = _is_detail_request(user_question, session_context)
        product_link = _md_link(product_name, f"/products/{product_id}" if product_id else None)

        ingredients = data.get("ingredients", [])
        lines = [f"{product_link} contains these ingredients:"]
        for ing in ingredients[: (24 if detail_mode else 12)]:
            amount = f" ({ing.get('amount')})" if ing.get("amount") else ""
            lines.append(f"• {ing.get('ingredient')}{amount}")
            if ing.get("brief_benefit"):
                benefit = _doc_excerpt(ing.get("brief_benefit"), max_chars=260 if detail_mode else 170, max_paragraphs=1)
                if benefit:
                    lines.append(f"  {benefit}")
        lines.append("Ask about any ingredient for more details.")
        src = _source_line([_md_link(product_name, f"/products/{product_id}" if product_id else None)])
        if src:
            lines.append(src)
        return "\n".join([l for l in lines if l]).strip()

    # -------------------------------------------------------------------------
    # 5.i HI <-> Remedy Relational (main)
    # -------------------------------------------------------------------------
    if route in {"hi_remedy_relationship", "remedy_disease_relationship"}:
        if data.get("multiple_remedies"):
            remedies = data.get("remedies", [])
            lines = ["There are multiple remedies available. Which one would you like to know about?\n"]
            for r in remedies:
                name = r.get("name")
                rid = r.get("id")
                link = f"/remedies/{rid}" if rid else None
                lines.append(f"• {_md_link(name, link)} — *\"How does {name} help?\"*")
            lines.append("\nAsk by remedy name, or click one above.")
            return "\n".join(lines)

        remedy = data.get("remedy_name") or data.get("name")
        remedy_id = data.get("remedy_id") or data.get("id")
        condition = data.get("health_issue_name") or data.get("condition_name")
        condition_id = data.get("health_issue_id") or data.get("condition_id")

        detail_mode = _is_detail_request(user_question, session_context)

        source_line = _source_line(
            [
                _md_link(remedy, f"/remedies/{remedy_id}" if remedy_id else None),
                _md_link(condition, f"/health-issues/{condition_id}" if condition_id else None),
            ]
        )

        intro = _adaptive_intro(
            user_question,
            why=f"You asked why **{remedy}** is used for **{condition}**.",
            how=f"You asked how **{remedy}** supports **{condition}**.",
            what=f"Here is how **{remedy}** relates to **{condition}**:",
            check=f"About **{remedy}** for **{condition}**:",
            neutral=f"**{remedy}** for **{condition}**:",
        )

        doc = data.get("relationship_doc") or data.get("doc_text") or data.get("doc_html") or data.get("remedy_overview")
        body = _doc_excerpt(doc, max_chars=2400 if detail_mode else 1100, max_paragraphs=8 if detail_mode else 3)

        parts = [intro]
        if body:
            parts.append(body)

        # Optional quick usage snippet
        if data.get("instructions"):
            parts.append(f"How to use: {data.get('instructions')}")
        if data.get("duration"):
            parts.append(f"Duration: {data.get('duration')}")

        if source_line:
            parts.append(source_line)
        return "\n\n".join([p for p in parts if p]).strip()

    # -------------------------------------------------------------------------
    # 5.ii HI <-> Remedy Instructions (sub)
    # -------------------------------------------------------------------------
    if route in {"hi_remedy_instructions", "remedy_details"}:
        if data.get("multiple_remedies"):
            remedies = data.get("remedies", [])
            lines = ["There are multiple baseline remedies. Which one do you mean?"]
            for r in remedies:
                rid = r.get("id", "")
                lines.append(f"• [{r.get('name')}](/remedies/{rid})")
            return "\n".join(lines)

        name = data.get("remedy_name") or data.get("name")
        remedy_id = data.get("remedy_id") or data.get("id")
        parts = [f"Here's how to use **{name}**:"]
        if data.get("instructions"):
            parts.append(f"**Instructions:** {data.get('instructions')}")
        if data.get("dosage") or data.get("dosage_amount"):
            parts.append(f"**Dosage:** {data.get('dosage') or data.get('dosage_amount')}")
        if data.get("duration"):
            parts.append(f"**Duration:** {data.get('duration')}")
        if data.get("warnings"):
            parts.append(f"**Warnings:** {data.get('warnings')}")
        src = _source_line([_md_link(name, f"/remedies/{remedy_id}" if remedy_id else None)])
        if src:
            parts.append(src)
        return "\n".join([p for p in parts if p]).strip()

    # -------------------------------------------------------------------------
    # 6) Foods (NEW plan + legacy compatibility)
    #
    # Supported routes:
    # - hi_foods_overview          (main: include + avoid)
    # - hi_food_include_overview   (sub: include only)
    # - hi_food_avoid_overview     (sub: avoid only)
    # - food_recommendations       (legacy route)
    #
    # Expected keys:
    # - health_issue_name/health_issue_id
    # - include: [{id,name,relationship_doc,reason,priority,benefits,notes,...}]
    # - avoid:   [{id,name,relationship_doc,reason,priority,risks,notes,...}]
    # -------------------------------------------------------------------------
    if route in {"hi_foods_overview", "hi_food_include_overview", "hi_food_avoid_overview", "food_recommendations"}:
        detail_mode = _is_detail_request(user_question, session_context)
        params = (session_context or {}).get("current_route_params") or {}

        include = data.get("include", []) or data.get("foods_to_include", []) or []
        avoid = data.get("avoid", []) or data.get("foods_to_avoid", []) or []

        # Normalize shape defensively
        def _norm_food_row(row: dict) -> dict:
            if not isinstance(row, dict):
                return {}
            return {
                "id": row.get("id") or row.get("food_id"),
                "name": row.get("name") or row.get("food_name"),
                "relationship_doc": row.get("relationship_doc") or row.get("doc_text") or row.get("doc_html"),
                "reason": row.get("reason"),
                "notes": row.get("notes"),
                "priority": row.get("priority"),
                "benefits": row.get("benefits") or [],
                "risks": row.get("risks") or [],
            }

        include = [_norm_food_row(r) for r in include if isinstance(r, dict)]
        avoid = [_norm_food_row(r) for r in avoid if isinstance(r, dict)]

        condition_id = data.get("health_issue_id") or data.get("condition_id")
        condition_name = data.get("health_issue_name") or data.get("condition_name") or "this condition"

        # Force bucket for include/avoid subroutes
        if route == "hi_food_include_overview":
            bucket = "include"
        elif route == "hi_food_avoid_overview":
            bucket = "avoid"
        else:
            bucket = _pick_food_bucket(user_question, params, include_count=len(include), avoid_count=len(avoid))

        if not include and not avoid:
            return f"No specific food guidance found for {condition_name} yet."

        parts: list[str] = []

        intro = _adaptive_intro(
            user_question,
            why=f"You asked why certain foods are helpful or harmful for {condition_name}.",
            how=f"You asked how to adjust diet for {condition_name}.",
            what=f"Here are food recommendations for {condition_name}:",
            check=f"Food guidance for {condition_name}:",
            neutral=f"Food guidance for {condition_name}:",
        )
        parts.append(intro)

        include_limit = 18 if detail_mode else 10
        avoid_limit = 18 if detail_mode else 10

        def _render_food_list(title: str, rows: list[dict], *, limit: int, is_include: bool) -> list[str]:
            out: list[str] = []
            if not rows:
                return out
            out.append(title)
            for f in rows[:limit]:
                fid = f.get("id")
                name = f.get("name") or "Unknown food"
                line = f"• {_md_link(name, f'/foods/{fid}' if fid else None)}"

                # Prefer HI<->Food link documentation first, then reason, then benefits/risks
                rel_doc = _doc_excerpt(f.get("relationship_doc"), max_chars=360 if detail_mode else 220, max_paragraphs=1)
                reason = _doc_excerpt(f.get("reason"), max_chars=260 if detail_mode else 180, max_paragraphs=1)

                if rel_doc:
                    line += f" — {rel_doc}"
                elif reason:
                    line += f" — {reason}"
                else:
                    if is_include and f.get("benefits"):
                        line += f" — {', '.join([b for b in f.get('benefits', []) if b][:2])}"
                    if (not is_include) and f.get("risks"):
                        line += f" — {', '.join([r for r in f.get('risks', []) if r][:2])}"

                out.append(line)
            return out

        if bucket in {"both", "include"}:
            parts.extend(_render_food_list("Foods to add / include:", include, limit=include_limit, is_include=True))

        if bucket == "both" and include and avoid:
            parts.append("")

        if bucket in {"both", "avoid"}:
            parts.extend(_render_food_list("Foods to limit / avoid:", avoid, limit=avoid_limit, is_include=False))

        source_line = _source_line(
            [_md_link(condition_name, f"/health-issues/{condition_id}#diet" if condition_id else None)]
        )
        if source_line:
            parts.append(f"\n{source_line}")

        return "\n".join([p for p in parts if p is not None and str(p).strip() != ""]).strip()

    # -------------------------------------------------------------------------
    # 6.sub) HI <-> Food relationship (WHY this food is beneficial/avoided)
    # Expected keys (from fetcher):
    # - health_issue_name/health_issue_id
    # - food_name/food_id
    # - relationship_type: include|avoid
    # - reason, notes, relationship_doc
    # - plus food-level fields: overview/benefits/risks/preparation_tips/etc.
    # -------------------------------------------------------------------------
    if route == "hi_food_relationship":
        detail_mode = _is_detail_request(user_question, session_context)

        condition_name = data.get("health_issue_name") or data.get("condition_name") or "this condition"
        condition_id = data.get("health_issue_id") or data.get("condition_id")

        food_name = data.get("food_name") or data.get("name") or "this food"
        food_id = data.get("food_id") or data.get("id")

        rel_type = (data.get("relationship_type") or "").strip().lower()  # include|avoid|None
        reason = data.get("reason")
        notes = data.get("notes")
        rel_doc = data.get("relationship_doc") or data.get("doc_text") or data.get("doc_html")

        food_overview = data.get("food_overview") or data.get("overview")
        benefits = data.get("benefits") or []
        risks = data.get("risks") or []
        prep = data.get("preparation_tips")
        serving = data.get("serving_suggestions")

        food_link = _md_link(food_name, f"/foods/{food_id}" if food_id else None)
        condition_link = _md_link(condition_name, f"/health-issues/{condition_id}" if condition_id else None)
        source_line = _source_line([food_link, condition_link])

        label = "beneficial" if rel_type == "include" else ("to avoid" if rel_type == "avoid" else "relevant")

        intro = _adaptive_intro(
            user_question,
            why=f"You asked why {food_link} is {label} for {condition_link or condition_name}.",
            how=f"You asked how {food_link} affects {condition_link or condition_name}.",
            what=f"Here is why {food_link} is {label} for {condition_link or condition_name}:",
            check=f"About {food_link} and {condition_link or condition_name}:",
            neutral=f"{food_link} for {condition_link or condition_name}:",
        )

        parts: list[str] = [intro]

        # Prefer relationship doc, then reason/notes, then food overview/benefits/risks
        body = _doc_excerpt(rel_doc, max_chars=2400 if detail_mode else 1200, max_paragraphs=8 if detail_mode else 3)
        if body:
            parts.append(body)

        reason_excerpt = _doc_excerpt(reason, max_chars=900 if detail_mode else 520, max_paragraphs=2)
        if reason_excerpt:
            parts.append(f"Reason:\n{reason_excerpt}")

        notes_excerpt = _doc_excerpt(notes, max_chars=900 if detail_mode else 520, max_paragraphs=2)
        if notes_excerpt:
            parts.append(f"Notes:\n{notes_excerpt}")

        if not body and not reason_excerpt:
            ov = _doc_excerpt(food_overview, max_chars=1100 if detail_mode else 620, max_paragraphs=4 if detail_mode else 2)
            if ov:
                parts.append(ov)

        if benefits and rel_type != "avoid":
            preview = ", ".join([b for b in benefits if b][:5])
            if preview:
                parts.append(f"General benefits: {preview}")

        if risks and rel_type != "include":
            preview = ", ".join([r for r in risks if r][:5])
            if preview:
                parts.append(f"General risks: {preview}")

        if prep:
            parts.append(f"Preparation tips: {_doc_excerpt(prep, max_chars=600 if detail_mode else 320, max_paragraphs=1)}")
        if serving:
            parts.append(f"Serving suggestions: {_doc_excerpt(serving, max_chars=600 if detail_mode else 320, max_paragraphs=1)}")

        if source_line:
            parts.append(source_line)

        return "\n\n".join([p for p in parts if p]).strip()

    # -------------------------------------------------------------------------
    # Symptom overview (kept)
    # -------------------------------------------------------------------------
    if route == "symptom_overview":
        name = data.get("name") or data.get("symptom_name")
        overview = data.get("overview")
        detailed_content = data.get("detailed_content") or data.get("content") or data.get("content_text")
        user_context = data.get("user_context")
        detail_mode = _is_detail_request(user_question, session_context)

        symptom_id = data.get("id") or data.get("symptom_id")
        condition_name = data.get("health_issue_name")
        condition_id = data.get("health_issue_id")

        clean_context = _normalize_user_context(user_context)

        intro = _adaptive_intro(
            user_question,
            why=f"You asked why {name} can appear in this condition.",
            how=f"You asked how {name} is linked here.",
            what=f"Here is what {name} means.",
            check=f"About {name}:",
            neutral=f"{name}:",
        )

        parts: list[str] = []
        if overview:
            parts.append(f"{intro}\n\n{_doc_excerpt(overview, max_chars=1000 if detail_mode else 620, max_paragraphs=2)}")
        else:
            parts.append(f"{intro}\n\n{name} is one of the symptoms you mentioned.")

        if detailed_content:
            details = _doc_excerpt(detailed_content, max_chars=2400 if detail_mode else 1100, max_paragraphs=8 if detail_mode else 3)
            if details:
                parts.append(f"\n\nDetailed overview:\n{details}")

        if clean_context:
            parts.append(f"\n\nYou described it as: {clean_context}")

        source_line = _source_line(
            [
                _md_link(name, f"/symptoms/{symptom_id}" if symptom_id else None),
                _md_link(condition_name, f"/health-issues/{condition_id}" if condition_id and condition_name else None),
            ]
        )
        if source_line:
            parts.append(f"\n\n{source_line}")

        return "\n".join(parts).strip()

    # -------------------------------------------------------------------------
    # Confirmed symptoms list (kept)
    # -------------------------------------------------------------------------
    if route == "confirmed_symptoms_list":
        symptoms = data.get("symptoms", [])
        if not symptoms:
            return "No symptoms have been confirmed yet."
        lines = ["Here are the symptoms you confirmed:"]
        for s in symptoms:
            sid = s.get("id")
            symptom_link = _md_link(s.get("name"), f"/symptoms/{sid}" if sid else None)
            line = f"• {symptom_link}"
            clean_context = _normalize_user_context(s.get("user_context"))
            if clean_context:
                line += f" - {clean_context}"
            lines.append(line)
        return "\n".join(lines)

    # -------------------------------------------------------------------------
    # Red flags (kept)
    # -------------------------------------------------------------------------
    if route == "red_flags":
        red_flags = data.get("red_flags", [])
        if not red_flags:
            return (
                "Specific red-flag entries are not configured for this condition.\n\n"
                "Safety guidance: seek urgent care if you have severe dizziness, fainting, confusion, chest pain, "
                "shortness of breath, persistent vomiting, or very high/very low blood sugar symptoms."
            )
        lines = ["**Important warning signs** — seek medical attention if you experience:"]
        for rf in red_flags:
            line = f"• **{rf.get('name')}**"
            if rf.get("message"):
                line += f" - {rf.get('message')}"
            lines.append(line)
        condition_id = data.get("health_issue_id")
        condition_name = data.get("health_issue_name")
        source_line = _source_line(
            [
                _md_link(
                    condition_name,
                    f"/health-issues/{condition_id}#red-flags" if condition_id and condition_name else None,
                )
            ]
        )
        if source_line:
            lines.append(f"\n{source_line}")
        return "\n".join(lines)

    # -------------------------------------------------------------------------
    # Fallback: return JSON
    # -------------------------------------------------------------------------
    return json.dumps(data, indent=2)
