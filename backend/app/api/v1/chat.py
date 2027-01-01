# backend/app/api/v1/chat.py

"""
Chat API endpoint - Symptom Checker with Question Flow.
"""
import logging
from datetime import datetime, timezone
from html.parser import HTMLParser

from fastapi import APIRouter, Depends, HTTPException, Request, status

from ...core.blocking_io import run_blocking_io
from ...core.rate_limit import limiter, CHAT_RATE_LIMIT
from .auth import get_current_user_from_cookie, require_csrf
from ...schemas.chat import (
    ChatApiResponse,
    ChatNormalResponse,
    IngredientDocPreview,
    PrescriptionPreviewDoctor,
    PrescriptionPreviewProduct,
    PrescriptionPreviewRemedy,
    PrescriptionPreviewFood,
    HealthIssuePrescriptionResponse,
    SymptomPrescriptionResponse,
    ChatRequest,
    ChatTurn,
)
from ...orchestrator import get_orchestrator
from ...services.chat.session_manager import SessionAccessError, get_session_manager
from ...services.chat.recommendation import get_recommendation_service
from ...services.chat.flow_dispatcher import dispatch_chat
from ...services.chat.intent_router import (
    classify_chat_intent,
    clear_removed_info_flow,
    has_active_guided_flow,
)
from ...services.chat.recommendation.data_fetchers import get_symptom_foods
from ...services.rag import answer_basic_question
from ...services.chat.guided_intake import handle_guided_intake, intake_state

router = APIRouter(tags=["chat"])
logger = logging.getLogger(__name__)
MAX_CHAT_MESSAGE_CHARS = 4000


def _normalize_requested_case(case_value: int | None) -> int | None:
    if case_value is None:
        return None
    return 1


def _guided_care_action(message: str) -> dict[str, str]:
    return {
        "id": "start_guided_care",
        "label": "Start guided care plan",
        "message": f"I want a guided care plan for: {message.strip()}",
    }


def _emergency_response() -> ChatNormalResponse:
    return ChatNormalResponse(
        mode="normal",
        message=(
            "Your message may include urgent warning signs. If symptoms feel severe, sudden, or dangerous, "
            "please seek emergency medical help now or contact local emergency services. "
            "I can explain general information, but urgent symptoms should be assessed by a clinician."
        ),
    )


def _format_question_response(question_data: dict) -> str:
    symptom = question_data["symptom"]
    question = question_data["question"]

    symptom_name = symptom.get("name", "this symptom")
    question_text = question.get("text", "")
    question_type = question.get("type", "yes_no")
    options = question.get("options", [])
    help_text = question.get("help_text", "")

    response = f"Regarding **{symptom_name}**:\n\n"
    response += f"**{question_text}**\n\n"

    if help_text:
        response += f"_{help_text}_\n\n"

    if question_type == "yes_no":
        response += "Please answer: **Yes** or **No**"
    elif question_type in ["single_choice", "multi_choice"] and options:
        response += "Options:\n"
        for i, opt in enumerate(options, 1):
            response += f"  {i}. {opt}\n"
    elif question_type in ["scale_1_5"]:
        response += "Rate from **1** (mild) to **5** (severe)"
    elif question_type in ["scale_1_10"]:
        response += "Rate from **1** (mild) to **10** (severe)"
    elif question_type == "duration":
        units = question.get("units", "days")
        response += f"Please provide the duration (in {units})"
    elif question_type == "numeric":
        units = question.get("units", "")
        response += f"Please provide a number{' (' + units + ')' if units else ''}"
    else:
        response += "Please describe in your own words"

    return response


def _clean_text(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _short_text(value: object, limit: int = 160) -> str:
    text = _clean_text(value)
    if not text:
        return ""
    for index, char in enumerate(text):
        if char in {".", "!", "?"} and index > 20:
            text = text[: index + 1]
            break
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "..."


class _FirstImageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.src: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.src or tag.lower() != "img":
            return
        for key, value in attrs:
            if key.lower() == "src" and value:
                self.src = value
                return


def _extract_first_image_url(content_html: object) -> str | None:
    html = str(content_html or "").strip()
    if not html:
        return None
    parser = _FirstImageParser()
    parser.feed(html)
    parser.close()
    src = _clean_text(parser.src)
    return src or None


def _find_health_issue_by_id(orchestrator, condition_id: str | None) -> dict:
    if not condition_id:
        return {}
    for issue in orchestrator.get_dataset("health_issues") or []:
        if _clean_text(issue.get("id")) == condition_id:
            return issue
    return {}


def _parse_iso_datetime(value: object) -> datetime | None:
    raw = _clean_text(value)
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _video_sort_key(video: dict) -> datetime:
    metadata = video.get("metadata") or {}
    for candidate in (
        video.get("updated_at"),
        video.get("created_at"),
        metadata.get("updated_at"),
        metadata.get("created_at"),
        metadata.get("published_at"),
    ):
        parsed = _parse_iso_datetime(candidate)
        if parsed is not None:
            return parsed
    return datetime.fromtimestamp(0, tz=timezone.utc)


def _pick_condition_video(orchestrator, condition_id: str | None) -> tuple[str | None, str | None]:
    if not condition_id:
        return None, None

    videos = orchestrator.get_dataset("videos") or []
    linked: list[dict] = []
    for video in videos:
        issue_ids = video.get("health_issue_ids") or []
        if isinstance(issue_ids, str):
            issue_ids = [issue_ids]
        if condition_id in issue_ids:
            linked.append(video)

    if not linked:
        return None, None

    published = [video for video in linked if _clean_text(video.get("status")).lower() == "published"]
    pool = published or linked

    for video in sorted(pool, key=_video_sort_key, reverse=True):
        video_url = _clean_text(video.get("source_url")) or _clean_text(video.get("embed_url"))
        if video_url:
            video_title = _clean_text(video.get("title")) or _clean_text(video.get("name")) or "Condition overview video"
            return video_url, video_title

    fallback = sorted(pool, key=_video_sort_key, reverse=True)[0] if pool else {}
    fallback_title = _clean_text(fallback.get("title")) or _clean_text(fallback.get("name")) or None
    return None, fallback_title


def _to_clean_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [_clean_text(item) for item in value if _clean_text(item)]
    if isinstance(value, tuple):
        return [_clean_text(item) for item in value if _clean_text(item)]
    text = _clean_text(value)
    return [text] if text else []


def _doctor_name(doctor: dict) -> str:
    return _clean_text(doctor.get("display_name")) or _clean_text(doctor.get("full_name")) or "Doctor"


def _doctor_sort_key(doctor: dict) -> tuple[int, int, int, str]:
    has_booking_rank = 0 if _clean_text(doctor.get("booking_url")) else 1
    featured_rank = 0 if bool(doctor.get("is_featured")) else 1
    try:
        sort_order = int(doctor.get("sort_order") or 0)
    except (TypeError, ValueError):
        sort_order = 0
    return has_booking_rank, featured_rank, sort_order, _doctor_name(doctor).lower()


def _load_doctors_for_preview(orchestrator) -> list[dict]:
    try:
        doctors = orchestrator.get_dataset("doctors") or []
        if isinstance(doctors, list):
            return doctors
    except Exception as exc:
        logger.warning("Failed to load doctors for prescription preview: %s", exc)

    return []


def _pick_recommended_doctor(orchestrator, condition_id: str | None) -> PrescriptionPreviewDoctor | None:
    doctors = _load_doctors_for_preview(orchestrator)
    if not doctors:
        return None

    active_doctors: list[dict] = []
    for doctor in doctors:
        status = _clean_text(doctor.get("status")).lower()
        if status and status != "active":
            continue
        active_doctors.append(doctor)

    if not active_doctors:
        return None

    matched_doctors: list[dict] = []
    if condition_id:
        for doctor in active_doctors:
            if condition_id in _to_clean_list(doctor.get("health_issue_ids")):
                matched_doctors.append(doctor)

    candidates = matched_doctors or active_doctors
    selected = sorted(candidates, key=_doctor_sort_key)[0]
    doctor_id = _clean_text(selected.get("id"))
    if not doctor_id:
        return None

    category_name_map = {
        _clean_text(item.get("id")): _clean_text(item.get("name"))
        for item in orchestrator.get_dataset("categories") or []
        if _clean_text(item.get("id"))
    }
    departments = [
        category_name_map.get(category_id) or category_id
        for category_id in _to_clean_list(selected.get("specialty_category_ids"))
    ]
    department = departments[0] if departments else None

    return PrescriptionPreviewDoctor(
        id=doctor_id,
        name=_doctor_name(selected),
        photo_url=_clean_text(selected.get("photo_url")) or None,
        department=department,
        intro=_short_text(selected.get("bio"), 180) or None,
        booking_url=_clean_text(selected.get("booking_url")) or None,
        library_path=f"/doctors/{doctor_id}",
    )


def _severity_label(value: object) -> str | None:
    text = _clean_text(value)
    if not text:
        return None
    return text.replace("_", " ").title()


def _looks_like_encoded_payload(text: str) -> bool:
    """Detect data-URI/base64-like payloads that should not be treated as chat text."""
    candidate = (text or "").strip()
    if not candidate:
        return False

    lowered = candidate.lower()
    if lowered.startswith(("data:image/", "data:application/", "data:audio/", "data:video/")):
        return True

    compact = "".join(candidate.split())
    if len(compact) < 1200:
        return False

    sample = compact[:5000]
    allowed = sum(1 for ch in sample if ch.isalnum() or ch in "+/=_-")
    allowed_ratio = allowed / max(len(sample), 1)
    whitespace_ratio = (len(candidate) - len(compact)) / max(len(candidate), 1)
    return allowed_ratio > 0.97 and whitespace_ratio < 0.02


def _parse_dosage_value(value: object) -> float:
    text = _clean_text(value)
    if not text:
        return 0.0
    values: list[float] = []
    current = ""
    for char in text:
        if char.isdigit() or char == ".":
            current += char
            continue
        if current:
            try:
                values.append(float(current))
            except ValueError:
                pass
            current = ""
    if current:
        try:
            values.append(float(current))
        except ValueError:
            pass
    return max(values) if values else 0.0


def _pick_higher_dosage(existing: object, candidate: object) -> str:
    existing_text = _clean_text(existing)
    candidate_text = _clean_text(candidate)
    if not candidate_text:
        return existing_text
    if not existing_text:
        return candidate_text
    if _parse_dosage_value(candidate_text) > _parse_dosage_value(existing_text):
        return candidate_text
    return existing_text


def _merge_ingredient_docs(
    existing: list[IngredientDocPreview],
    incoming: list[IngredientDocPreview],
) -> list[IngredientDocPreview]:
    merged = list(existing)
    seen = {
        (
            _clean_text(doc.ingredient).lower(),
            _clean_text(doc.amount).lower(),
            _clean_text(doc.doc).lower(),
        )
        for doc in merged
    }
    for doc in incoming:
        key = (
            _clean_text(doc.ingredient).lower(),
            _clean_text(doc.amount).lower(),
            _clean_text(doc.doc).lower(),
        )
        if key in seen:
            continue
        merged.append(doc)
        seen.add(key)
    return merged


def _format_prescription_text(
    condition_name: str | None,
    condition_overview: str | None,
    baseline_product_ids: list[str],
    products: list,
    remedies: list,
) -> str:
    """
    Format prescription as printable text.
    """
    lines = [
        "PRESCRIPTION",
        "",
        "Patient Name: ____________________",
        "Date: ____________________",
        "",
        "---",
        "",
        "Your prescription is:",
        "",
    ]

    baseline_set = set(baseline_product_ids or [])
    item_num = 1

    for product in products:
        pid = product.id if hasattr(product, "id") else product.get("id")
        name = product.name if hasattr(product, "name") else product.get("name")
        dosage = product.dosage if hasattr(product, "dosage") else product.get("dosage")
        target_symptoms = product.target_symptoms if hasattr(product, "target_symptoms") else product.get("target_symptoms", [])

        if pid in baseline_set and not target_symptoms:
            reason = f"Baseline for {condition_name}" if condition_name else "Baseline"
        elif target_symptoms:
            reason = ", ".join(target_symptoms[:2])
        else:
            reason = f"For {condition_name}" if condition_name else ""

        lines.append(f"{item_num}. **{name}** - {reason}")
        if dosage:
            lines.append(f"   Dosage: {dosage}")
        lines.append("")
        item_num += 1

    if remedies:
        lines.append("**Home Remedies:**")
        lines.append("")
        for remedy in remedies:
            name = remedy.name if hasattr(remedy, "name") else remedy.get("name")
            usage = remedy.usage if hasattr(remedy, "usage") else remedy.get("usage")
            target_symptoms = remedy.target_symptoms if hasattr(remedy, "target_symptoms") else remedy.get("target_symptoms", [])

            reason = ", ".join(target_symptoms[:2]) if target_symptoms else ""
            lines.append(f"{item_num}. **{name}**" + (f" - {reason}" if reason else ""))
            if usage:
                lines.append(f"   Usage: {usage}")
            lines.append("")
            item_num += 1

    lines.append("---")
    lines.append("")

    if condition_name:
        lines.append(f"**About {condition_name}:**")
        lines.append("")
        if condition_overview:
            lines.append(condition_overview)
        lines.append("")

    return "\n".join(lines)


# -----------------------------------------------------------------------------
# HealthIssue ↔ Food links loader from health_issue_foods dataset/table
# -----------------------------------------------------------------------------
def _load_health_issue_food_links(orchestrator, health_issue_id: str) -> tuple[list[dict], list[dict]]:
    """
    Loads HealthIssue ↔ Food links from dataset/table `health_issue_foods` (or similar).
    Returns: (foods_to_include_links, foods_to_avoid_links)

    Expected row shape (flexible):
      - health_issue_id
      - food_id
      - relationship_type: include|avoid (or helps|worsens etc)
      - reason, notes, priority, doc_text, doc_html
    """

    if not health_issue_id:
        return [], []

    candidates = [
        "health_issue_foods",
        "health_issue_food",
        "health_issue_food_links",
        "health_issue_food_link",
    ]

    rows: list[dict] = []
    for name in candidates:
        try:
            data = orchestrator.get_dataset(name)
            if isinstance(data, list) and data:
                rows = data
                break
        except Exception:
            continue

    if not rows:
        return [], []

    include_links: list[dict] = []
    avoid_links: list[dict] = []

    def _rel_bucket(row: dict) -> str:
        if row.get("is_avoid") is True:
            return "avoid"
        rel = _clean_text(row.get("relationship_type") or row.get("type") or row.get("category")).lower()
        if rel in {"avoid", "to_avoid", "worsens", "worsen", "limit", "bad"}:
            return "avoid"
        if rel in {"include", "to_include", "helps", "help", "beneficial", "eat", "good"}:
            return "include"
        return "include"

    for row in rows:
        if _clean_text(row.get("health_issue_id")) != health_issue_id:
            continue

        food_id = _clean_text(row.get("food_id"))
        if not food_id:
            continue

        link = {
            "food_id": food_id,
            "reason": row.get("reason"),
            "notes": row.get("notes"),
            "priority": row.get("priority"),
            "doc_text": row.get("doc_text"),
            "doc_html": row.get("doc_html"),
        }

        if _rel_bucket(row) == "avoid":
            avoid_links.append(link)
        else:
            include_links.append(link)

    return include_links, avoid_links


def _build_food_preview(orchestrator, links: list[dict]) -> list[PrescriptionPreviewFood]:
    """
    Build HealthIssue ↔ Food preview list from link dicts.
    """
    if not links:
        return []

    foods_dataset = orchestrator.get_dataset("foods") or []
    foods_map = {f.get("id"): f for f in foods_dataset if f.get("id")}

    def _prio(link: dict) -> int:
        try:
            return int(link.get("priority") or 5)
        except Exception:
            return 5

    items: list[PrescriptionPreviewFood] = []
    for link in sorted(links, key=_prio):
        food_id = _clean_text(link.get("food_id"))
        if not food_id:
            continue

        food = foods_map.get(food_id) or {}
        name = _clean_text(food.get("name")) or food_id
        image_url = _clean_text(food.get("image_url")) or None

        reason = _clean_text(link.get("reason")) or None
        notes = _clean_text(link.get("notes")) or None
        relationship_doc = _clean_text(link.get("doc_text") or link.get("doc_html")) or None

        if not reason:
            benefits = food.get("benefits") or []
            if isinstance(benefits, list) and benefits:
                reason = _short_text(benefits[0], 120) or None
        if not reason:
            reason = _short_text(food.get("overview") or food.get("content_text"), 120) or None

        items.append(
            PrescriptionPreviewFood(
                id=food_id,
                name=name,
                image_url=image_url,
                priority=_prio(link),
                short_reason=reason,
                notes=notes,
                library_path=f"/foods/{food_id}",
                relationship_doc=relationship_doc,
            )
        )

    return items


@router.get("/chat/prescription/{session_id}")
def get_prescription_preview(
    session_id: str,
    current_user: dict = Depends(get_current_user_from_cookie),
) -> HealthIssuePrescriptionResponse | SymptomPrescriptionResponse:
    """
    Returns a prescription preview. The response type depends on the session's flow.
    """
    session_manager = get_session_manager()
    recommendation_service = get_recommendation_service()
    orchestrator = get_orchestrator()
    current_user_id = current_user.get("id")

    try:
        session = session_manager.get_session(session_id, user_id=current_user_id)
    except SessionAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    # Determine flow (default to health_issue if not set)
    track = session.get("case_1_track", "health_issue")
    logger.info(f"Prescription preview: session {session_id}, track = {track}")

    # ------------------------------------------------------------------------
    # For info-only flows (product, remedy, food), there is no prescription.
    # Return a not-ready response early.
    # ------------------------------------------------------------------------
    if track in {"product", "remedy", "food"}:
        logger.info("Prescription preview called for %s flow - returning not ready", track)
        return HealthIssuePrescriptionResponse(
            flow="health_issue",  # placeholder, frontend only uses ready flag and notice
            session_id=session_id,
            ready=False,
            notice=f"This session is in {track} mode, which does not generate a prescription. Please ask your question about the {track}."
        )

    state = session.get("state", "initial")
    assessment_ready = state in {"recommendations", "follow_up"}

    # Helper to create a minimal response when not ready
    def _not_ready_response(flow: str) -> HealthIssuePrescriptionResponse | SymptomPrescriptionResponse:
        notice = "Prescription preview will appear after Q&A is complete and recommendations are generated."
        if flow == "symptom":
            return SymptomPrescriptionResponse(
                flow="symptom",
                session_id=session_id,
                ready=False,
                notice=notice,
            )
        else:
            return HealthIssuePrescriptionResponse(
                flow="health_issue",
                session_id=session_id,
                ready=False,
                notice=notice,
            )

    intake = intake_state(session)
    if intake:
        if intake.get("status") != "completed":
            return _not_ready_response(track)
        from ...services.chat.guided_intake import completion_response
        summary = completion_response(intake).message
        products = [PrescriptionPreviewProduct(
            id=option.get("id") or f"source_reference_{index}",name=option["name"],dosage=None,
            short_reason="Documented source option requiring clinician/pharmacist review.",
            library_path=f"/products/{option['id']}" if option.get("id") else f"/health-issues/{intake['entity_id']}",
        ) for index,option in enumerate(intake.get("options") or [])]
        common = {"session_id":session_id,"ready":True,"review_required":True,"products":products,"recommendation_text":summary,
                  "notice":"Educational source references only. No personalized medicine or dose has been prescribed."}
        if track == "symptom":
            return SymptomPrescriptionResponse(flow="symptom",symptom_id=intake["entity_id"],symptom_name=intake["entity_name"],**common)
        return HealthIssuePrescriptionResponse(flow="health_issue",condition_id=intake["entity_id"],condition_name=intake["entity_name"],**common)

    if not assessment_ready:
        return _not_ready_response(track)

    health_issue = session.get("health_issue") or {}
    condition_id = _clean_text(health_issue.get("id")) or _clean_text(session.get("health_issue_id")) or None
    if condition_id and not _clean_text(health_issue.get("id")):
        resolved_health_issue = _find_health_issue_by_id(orchestrator, condition_id)
        if resolved_health_issue:
            health_issue = {**resolved_health_issue, **health_issue}

    existing_include = health_issue.get("foods_to_include") or []
    existing_avoid = health_issue.get("foods_to_avoid") or []
    if condition_id and (not existing_include and not existing_avoid):
        include_links, avoid_links = _load_health_issue_food_links(orchestrator, condition_id)
        if include_links or avoid_links:
            health_issue = {
                **health_issue,
                "foods_to_include": include_links,
                "foods_to_avoid": avoid_links,
            }

    condition_name = _clean_text(health_issue.get("name")) or None
    condition_overview = _clean_text(health_issue.get("overview")) or None
    condition_image_url = _extract_first_image_url(health_issue.get("content_html"))
    condition_video_url, condition_video_title = _pick_condition_video(orchestrator, condition_id)
    severity = _severity_label(health_issue.get("severity_class"))
    red_flag_ids = health_issue.get("red_flag_ids") or []
    red_flag_names = [
        _clean_text(flag.get("name"))
        for flag in recommendation_service.get_red_flags_by_ids(red_flag_ids)
        if _clean_text(flag.get("name"))
    ]

    symptoms_raw = session.get("confirmed_symptoms") or session.get("matched_symptoms") or []
    symptom_names_by_id: dict[str, str] = {}
    for symptom in symptoms_raw:
        symptom_id = symptom.get("id")
        symptom_name = _clean_text(symptom.get("name"))
        if symptom_id and symptom_name:
            symptom_names_by_id[symptom_id] = symptom_name
    symptom_ids = list(symptom_names_by_id.keys())
    symptoms = list(symptom_names_by_id.values())

    # If there is no condition and no symptoms, still return a minimal response
    if not condition_id and not symptom_ids:
        return _not_ready_response(track)

    # ---- Data collection (unchanged) ----
    product_symptom_map: dict[str, set[str]] = {}
    direct_product_dosage_map: dict[str, str] = {}
    hi_symptom_product_dosage_map: dict[str, str] = {}
    question_product_dosage_map: dict[str, str] = {}
    baseline_product_dosage_map: dict[str, str] = {}
    question_product_reason_map: dict[str, list[str]] = {}
    product_ingredient_docs_map: dict[str, list[IngredientDocPreview]] = {}
    remedy_symptom_map: dict[str, set[str]] = {}
    remedy_relationship_doc_map: dict[str, str] = {}

    for symptom in symptoms_raw:
        symptom_name = _clean_text(symptom.get("name"))
        if not symptom_name:
            continue

        for link in symptom.get("linked_products") or []:
            product_id = link.get("product_id")
            if not product_id:
                continue
            product_symptom_map.setdefault(product_id, set()).add(symptom_name)
            dosage = _clean_text(link.get("dosage"))
            if dosage:
                direct_product_dosage_map[product_id] = _pick_higher_dosage(
                    direct_product_dosage_map.get(product_id),
                    dosage,
                )

            ingredient_docs: list[IngredientDocPreview] = []
            for ing in link.get("ingredient_docs") or []:
                ing_name = _clean_text(ing.get("ingredient"))
                if ing_name:
                    ingredient_docs.append(
                        IngredientDocPreview(
                            ingredient=ing_name,
                            amount=_clean_text(ing.get("amount")) or None,
                            doc=_clean_text(ing.get("doc_text") or ing.get("doc_html")) or None,
                        )
                    )
            if ingredient_docs:
                product_ingredient_docs_map[product_id] = _merge_ingredient_docs(
                    product_ingredient_docs_map.get(product_id, []),
                    ingredient_docs,
                )

        for link in symptom.get("linked_remedies") or []:
            remedy_id = link.get("remedy_id")
            if not remedy_id:
                continue
            remedy_symptom_map.setdefault(remedy_id, set()).add(symptom_name)
            doc = _clean_text(link.get("doc_text") or link.get("doc_html"))
            if doc and remedy_id not in remedy_relationship_doc_map:
                remedy_relationship_doc_map[remedy_id] = doc

    if condition_id and symptom_names_by_id:
        disease_symptom_links = orchestrator.get_dataset("disease_symptoms")
        for link in disease_symptom_links:
            if link.get("disease_id") != condition_id:
                continue
            symptom_id = link.get("symptom_id")
            symptom_name = symptom_names_by_id.get(symptom_id)
            if not symptom_name:
                continue

            for chunk in link.get("doc_ingredient_chunks") or []:
                product_id = chunk.get("product_id")
                if not product_id:
                    continue
                product_symptom_map.setdefault(product_id, set()).add(symptom_name)
                dosage = _clean_text(chunk.get("dosage"))
                if dosage:
                    hi_symptom_product_dosage_map[product_id] = _pick_higher_dosage(
                        hi_symptom_product_dosage_map.get(product_id),
                        dosage,
                    )

                ingredient_docs: list[IngredientDocPreview] = []
                for ing in chunk.get("ingredients") or []:
                    ing_name = _clean_text(ing.get("ingredient"))
                    if ing_name:
                        ingredient_docs.append(
                            IngredientDocPreview(
                                ingredient=ing_name,
                                amount=_clean_text(ing.get("amount")) or None,
                                doc=_clean_text(ing.get("doc_text") or ing.get("doc_html")) or None,
                            )
                        )
                if ingredient_docs:
                    product_ingredient_docs_map[product_id] = _merge_ingredient_docs(
                        product_ingredient_docs_map.get(product_id, []),
                        ingredient_docs,
                    )

            for chunk in link.get("doc_remedy_chunks") or []:
                remedy_id = chunk.get("remedy_id")
                if not remedy_id:
                    continue
                remedy_symptom_map.setdefault(remedy_id, set()).add(symptom_name)
                doc = _clean_text(chunk.get("doc_text") or chunk.get("doc_html"))
                if doc and remedy_id not in remedy_relationship_doc_map:
                    remedy_relationship_doc_map[remedy_id] = doc

    for decision in session.get("question_product_decisions") or []:
        if not isinstance(decision, dict):
            continue
        product_id = _clean_text(decision.get("product_id"))
        if not product_id:
            continue

        symptom_name = _clean_text(decision.get("symptom_name"))
        symptom_id = _clean_text(decision.get("symptom_id"))
        if not symptom_name and symptom_id:
            symptom_name = symptom_names_by_id.get(symptom_id, "")
        if symptom_name:
            product_symptom_map.setdefault(product_id, set()).add(symptom_name)

        dosage = _clean_text(decision.get("dosage"))
        if dosage:
            question_product_dosage_map[product_id] = _pick_higher_dosage(
                question_product_dosage_map.get(product_id),
                dosage,
            )

        reason = _clean_text(decision.get("reason") or decision.get("question_text"))
        if reason:
            existing = question_product_reason_map.setdefault(product_id, [])
            if reason.lower() not in {_clean_text(item).lower() for item in existing}:
                existing.append(reason)

    for doc in health_issue.get("baseline_product_docs") or []:
        product_id = doc.get("product_id")
        dosage = _clean_text(doc.get("dosage"))
        if product_id and dosage:
            baseline_product_dosage_map[product_id] = _pick_higher_dosage(
                baseline_product_dosage_map.get(product_id),
                dosage,
            )

    product_dosage_map: dict[str, str] = {}
    all_dosage_product_ids = (
        set(direct_product_dosage_map)
        | set(hi_symptom_product_dosage_map)
        | set(question_product_dosage_map)
        | set(baseline_product_dosage_map)
    )
    for product_id in all_dosage_product_ids:
        symptom_dosage = hi_symptom_product_dosage_map.get(product_id) or direct_product_dosage_map.get(product_id)
        resolved = _pick_higher_dosage(baseline_product_dosage_map.get(product_id), symptom_dosage)
        resolved = _pick_higher_dosage(resolved, question_product_dosage_map.get(product_id))
        if resolved:
            product_dosage_map[product_id] = resolved

    baseline_product_ids = health_issue.get("baseline_product_ids") or []
    symptom_products = recommendation_service.get_symptom_products(symptom_ids)
    product_order: list[str] = []

    for product_id in baseline_product_ids:
        if product_id and product_id not in product_order:
            product_order.append(product_id)

    for product in symptom_products:
        product_id = product.get("id")
        if product_id and product_id not in product_order:
            product_order.append(product_id)

    for product_id in product_ingredient_docs_map.keys():
        if product_id and product_id not in product_order:
            product_order.append(product_id)

    for product_id in question_product_reason_map.keys():
        if product_id and product_id not in product_order:
            product_order.append(product_id)

    products_dataset = orchestrator.get_dataset("products")
    products_map = {product.get("id"): product for product in products_dataset if product.get("id") in set(product_order)}

    products: list[PrescriptionPreviewProduct] = []
    for product_id in product_order:
        product = products_map.get(product_id) or {}
        name = _clean_text(product.get("name")) or product_id
        image_urls = product.get("image_urls") or []
        image_url = image_urls[0] if isinstance(image_urls, list) and image_urls else None
        dosage = product_dosage_map.get(product_id) or _clean_text(product.get("recommended_dosage")) or None
        directions = _clean_text(product.get("directions")) or None
        target_symptoms = sorted(product_symptom_map.get(product_id, set()))
        ingredient_docs = product_ingredient_docs_map.get(product_id, [])

        reason = ""
        if ingredient_docs:
            for ing_doc in ingredient_docs[:2]:
                if ing_doc.doc:
                    reason = _short_text(ing_doc.doc, 120)
                    break
        if not reason and question_product_reason_map.get(product_id):
            reason = _short_text(question_product_reason_map[product_id][0], 120)
        if not reason and target_symptoms:
            reason = f"Targets {', '.join(target_symptoms[:3]).lower()} symptoms."
        if not reason:
            reason = _short_text(product.get("overview") or product.get("content_text"))

        products.append(
            PrescriptionPreviewProduct(
                id=product_id,
                name=name,
                image_url=image_url,
                dosage=dosage,
                directions=directions,
                short_reason=reason or None,
                target_symptoms=target_symptoms,
                library_path=f"/products/{product_id}",
                ingredient_docs=ingredient_docs,
            )
        )

    baseline_remedy_ids = health_issue.get("baseline_remedy_ids") or []
    symptom_remedies = recommendation_service.get_symptom_remedies(symptom_ids)
    remedy_order: list[str] = []

    for remedy_id in baseline_remedy_ids:
        if remedy_id and remedy_id not in remedy_order:
            remedy_order.append(remedy_id)

    for remedy in symptom_remedies:
        remedy_id = remedy.get("id")
        if remedy_id and remedy_id not in remedy_order:
            remedy_order.append(remedy_id)

    for remedy_id in remedy_relationship_doc_map.keys():
        if remedy_id and remedy_id not in remedy_order:
            remedy_order.append(remedy_id)

    remedies_dataset = orchestrator.get_dataset("remedies")
    remedies_map = {remedy.get("id"): remedy for remedy in remedies_dataset if remedy.get("id") in set(remedy_order)}

    remedies: list[PrescriptionPreviewRemedy] = []
    for remedy_id in remedy_order:
        remedy = remedies_map.get(remedy_id) or {}
        name = _clean_text(remedy.get("name")) or remedy_id
        usage = _short_text(remedy.get("instructions") or remedy.get("dosage_amount"))
        target_symptoms = sorted(remedy_symptom_map.get(remedy_id, set()))
        relationship_doc = remedy_relationship_doc_map.get(remedy_id)

        reason = ""
        if relationship_doc:
            reason = _short_text(relationship_doc, 120)
        if not reason and target_symptoms:
            reason = f"Used for {', '.join(target_symptoms[:3]).lower()} relief."
        if not reason:
            reason = _short_text(remedy.get("overview") or remedy.get("content_text") or remedy.get("action_type"))

        remedies.append(
            PrescriptionPreviewRemedy(
                id=remedy_id,
                name=name,
                usage=usage or None,
                short_reason=reason or None,
                target_symptoms=target_symptoms,
                library_path=f"/remedies/{remedy_id}",
                relationship_doc=relationship_doc,
            )
        )

    # ---- Foods handling ----
    # For health issue flow, use health issue foods (already loaded)
    foods_to_include = []
    foods_to_avoid = []

    if track == "health_issue":
        foods_to_include_links = health_issue.get("foods_to_include") or []
        foods_to_avoid_links = health_issue.get("foods_to_avoid") or []
        foods_to_include = _build_food_preview(orchestrator, foods_to_include_links)
        foods_to_avoid = _build_food_preview(orchestrator, foods_to_avoid_links)
    else:  # symptom flow
        symptom = session.get("symptom") or (session.get("confirmed_symptoms")[0] if session.get("confirmed_symptoms") else {})
        symptom_id = symptom.get("id")
        if symptom_id:
            include_foods, avoid_foods = get_symptom_foods([symptom_id])
            # Convert to link format expected by _build_food_preview
            include_links = [
                {
                    "food_id": f["id"],
                    "reason": f.get("_link_data", {}).get("reason"),
                    "notes": f.get("_link_data", {}).get("notes"),
                    "priority": f.get("_link_data", {}).get("priority", 5),
                    "doc_text": f.get("_link_data", {}).get("doc_text"),
                }
                for f in include_foods
            ]
            avoid_links = [
                {
                    "food_id": f["id"],
                    "reason": f.get("_link_data", {}).get("reason"),
                    "notes": f.get("_link_data", {}).get("notes"),
                    "priority": f.get("_link_data", {}).get("priority", 5),
                    "doc_text": f.get("_link_data", {}).get("doc_text"),
                }
                for f in avoid_foods
            ]
            foods_to_include = _build_food_preview(orchestrator, include_links)
            foods_to_avoid = _build_food_preview(orchestrator, avoid_links)

    recommendation_text: str | None = None
    try:
        session_for_text = dict(session)
        session_for_text["health_issue"] = health_issue
        recommendation_text = recommendation_service.format_recommendations(session_for_text)

        from ...services.chat.recommendation.followup_context import build_followup_context
        session["followup_context"] = build_followup_context(session_for_text)
    except Exception as exc:
        logger.warning("Failed to generate recommendation text for preview: %s", exc)
        recommendation_text = None

    if not recommendation_text:
        fallback_parts = []
        if condition_name:
            fallback_parts.append(f"Recommendations prepared for {condition_name}.")
        if condition_overview:
            fallback_parts.append(condition_overview)
        recommendation_text = "\n\n".join(fallback_parts) or None

    rag_recommendation_answer = _clean_text(session.get("guided_rag_recommendation_answer"))
    if rag_recommendation_answer:
        if recommendation_text:
            recommendation_text = f"{rag_recommendation_answer}\n\n{recommendation_text}"
        else:
            recommendation_text = rag_recommendation_answer

    prescription_text = recommendation_text
    recommended_doctor = _pick_recommended_doctor(orchestrator, condition_id)

    ready = bool(condition_name or products or remedies or recommendation_text or foods_to_include or foods_to_avoid)
    notice = "No prescription yet. Continue the chat and we will prepare one." if not ready else None

    # Return flow-specific response
    if track == "symptom":
        symptom = session.get("symptom") or (session.get("confirmed_symptoms")[0] if session.get("confirmed_symptoms") else {})
        return SymptomPrescriptionResponse(
            flow="symptom",
            session_id=session_id,
            ready=ready,
            symptom_id=_clean_text(symptom.get("id")),
            symptom_name=_clean_text(symptom.get("name")),
            symptom_overview=_clean_text(symptom.get("overview")) or None,
            products=products,
            remedies=remedies,
            foods_to_include=foods_to_include,
            foods_to_avoid=foods_to_avoid,
            recommended_doctor=recommended_doctor,
            recommendation_text=recommendation_text,
            prescription_text=prescription_text,
            notice=notice,
        )
    else:
        return HealthIssuePrescriptionResponse(
            flow="health_issue",
            session_id=session_id,
            ready=ready,
            condition_id=condition_id,
            condition_name=condition_name,
            condition_overview=condition_overview,
            condition_image_url=condition_image_url,
            condition_video_url=condition_video_url,
            condition_video_title=condition_video_title,
            severity=severity,
            symptoms=symptoms,
            red_flags=red_flag_names,
            products=products,
            remedies=remedies,
            foods_to_include=foods_to_include,
            foods_to_avoid=foods_to_avoid,
            recommended_doctor=recommended_doctor,
            recommendation_text=recommendation_text,
            prescription_text=prescription_text,
            notice=notice,
        )


@router.post("/chat/message", response_model=ChatApiResponse)
@limiter.limit(CHAT_RATE_LIMIT)
async def send_msg(
    request: Request,
    payload: ChatRequest,
    current_user: dict = Depends(get_current_user_from_cookie),
    _: None = Depends(require_csrf),
) -> ChatApiResponse:
    session_manager = get_session_manager()
    current_user_id = current_user.get("id")
    requested_case = _normalize_requested_case(payload.case)

    logger.info(
        "Chat request: session_id=%s requested_case=%s",
        payload.session_id,
        requested_case,
    )

    try:
        session = await run_blocking_io(session_manager.get_session, payload.session_id, user_id=current_user_id)
    except SessionAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    # The frontend may still send case=1 for legacy compatibility. Do not let
    # that alone start a guided flow; the LLM router or explicit CTA decides.
    if session.get("case_1_track") and session.get("case") is None:
        session["case"] = 1

    chat_turns = session["turns"]
    turn_number = len([t for t in chat_turns if t.role == "user"]) + 1
    user_message = payload.message.strip()

    if not user_message:
        return ChatNormalResponse(
            mode="normal",
            message="Please enter your question in plain text.",
        )

    if len(user_message) > MAX_CHAT_MESSAGE_CHARS:
        return ChatNormalResponse(
            mode="normal",
            message=(
                f"Your message is too long ({len(user_message)} chars). "
                f"Please keep it under {MAX_CHAT_MESSAGE_CHARS} characters."
            ),
        )

    if _looks_like_encoded_payload(user_message):
        logger.warning(
            "Blocked encoded/binary-like payload in chat message: session_id=%s, chars=%s",
            payload.session_id,
            len(user_message),
        )
        return ChatNormalResponse(
            mode="normal",
            message=(
                "That looks like encoded/binary content (for example, image/base64 text). "
                "Please send a normal text question instead."
            ),
        )

    user_turn = ChatTurn(
        count=turn_number,
        role="user",
        content=user_message,
        timestamp=datetime.now(timezone.utc),
    )
    chat_turns.append(user_turn)
    await run_blocking_io(session_manager.save_message, payload.session_id, "user", user_message)

    routed_message = user_message

    clear_removed_info_flow(session)

    intent = classify_chat_intent(
        user_message=routed_message,
        session=session,
        chat_turns=chat_turns,
        explicit_action=payload.action,
    )
    logger.info(
        "Intent router: intent=%s confidence=%.2f start_flow=%s reason=%s",
        intent.intent,
        intent.confidence,
        intent.should_start_flow,
        intent.reason,
    )
    session["last_intent"] = intent.intent
    session["last_intent_confidence"] = intent.confidence
    session["last_intent_reason"] = intent.reason
    session["last_intent_evidence"] = intent.rag_evidence[:6]

    try:
        if intent.intent == "emergency_or_red_flag":
            interrupted = intake_state(session)
            if interrupted:
                interrupted["status"] = "stopped_safety"
                session["state"] = "intake_stopped"
            response = _emergency_response()
        elif intake_state(session) and intent.intent == "continue_existing_flow":
            response = await run_blocking_io(handle_guided_intake, session, routed_message)
        elif intent.intent in {"start_guided_health_issue_flow", "start_symptom_flow"}:
            response = await run_blocking_io(handle_guided_intake, session, routed_message, explicit=payload.action == "start_guided_care")
            if response is None:
                response = ChatNormalResponse(mode="normal",message="Please name the disease or symptom you want to discuss so I can start the questionnaire.")
        elif intent.intent == "clarify":
            response = ChatNormalResponse(
                mode="normal",
                message=intent.clarifying_question or "Do you want general information, or do you want to start a guided care plan?",
                actions=[_guided_care_action(routed_message)],
            )
        elif intent.intent == "basic_qa" and (
            not has_active_guided_flow(session)
            or str(session.get("state") or "") not in {"recommendations", "follow_up"}
        ):
            rag_answer = await run_blocking_io(answer_basic_question, routed_message, chat_turns)
            message = rag_answer.answer
            if has_active_guided_flow(session) and str(session.get("state") or "") not in {"recommendations", "follow_up"}:
                message = (
                    f"{rag_answer.answer}\n\n"
                    "When you are ready, answer the current guided question so I can continue your plan."
                )
            response = ChatNormalResponse(
                mode="normal",
                message=message,
                citations=[citation.to_dict() for citation in rag_answer.citations] or None,
                actions=None if has_active_guided_flow(session) else [_guided_care_action(routed_message)],
            )
        else:
            if intent.intent in {"start_guided_health_issue_flow", "start_symptom_flow"} or payload.action == "start_guided_care":
                session["case"] = 1
            response = await dispatch_chat(
                session=session,
                user_message=routed_message,
                turn_number=turn_number,
                chat_turns=chat_turns,
                session_id=payload.session_id,
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception(
            "Chat dispatch failed: session_id=%s state=%s track=%s error=%s",
            payload.session_id,
            session.get("state"),
            session.get("case_1_track"),
            exc,
        )
        response = ChatNormalResponse(
            mode="normal",
            message=(
                "I'm having trouble loading the latest recommendation data right now. "
                "Please try again in a moment."
            ),
        )

    # Safety: ensure we always append assistant turn for fallback paths
    last_turn = chat_turns[-1] if chat_turns else None
    already_appended = bool(last_turn and last_turn.role == "assistant" and last_turn.count == turn_number)

    if not already_appended:
        msg = ""
        if isinstance(response, ChatNormalResponse):
            msg = response.message or ""
        assistant_turn = ChatTurn(
            count=turn_number,
            role="assistant",
            content=msg,
            timestamp=datetime.now(timezone.utc),
        )
        chat_turns.append(assistant_turn)
        await run_blocking_io(session_manager.save_message, payload.session_id, "assistant", msg)

    if session.get("case_1_track") and session.get("case") is None:
        session["case"] = 1

    await run_blocking_io(session_manager.save_session, payload.session_id, session, user_id=current_user_id)
    logger.info(
        "Chat response: state=%s case=%s track=%s",
        session.get("state"),
        session.get("case"),
        session.get("case_1_track"),
    )
    return response
