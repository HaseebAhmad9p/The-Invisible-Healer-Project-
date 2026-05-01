from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from .auth import get_current_user_from_cookie, require_csrf
from ...schemas.chat import ChatTurn
from ...schemas.chat_history import ChatHistorySession, ChatSessionUpdateRequest, HistoryEntry
from ...services.storage.supabase_store import get_supabase_store

router = APIRouter(tags=["chat_history"])


def _clean_text(value: object) -> str:
    return " ".join(str(value or "").split()).strip()


def _short_text(value: object, limit: int = 72) -> str:
    text = _clean_text(value)
    if not text:
        return ""
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _parse_datetime(value: object) -> datetime | None:
    raw = _clean_text(value)
    if not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _relative_time_label(value: datetime | None) -> str:
    if value is None:
        return "Recent"
    now = datetime.now(timezone.utc)
    day_delta = (now.date() - value.date()).days
    if day_delta <= 0:
        return "Today"
    if day_delta == 1:
        return "Yesterday"
    if day_delta < 7:
        return f"{day_delta} days ago"
    return value.strftime("%b %d")


def _session_fallback_title(session_id: str) -> str:
    suffix = session_id[-8:] if len(session_id) >= 8 else session_id
    return f"Session {suffix}"


def _latest_preview_for_session(session_id: str) -> str:
    store = get_supabase_store()
    message_rows = (
        store.client.table("chat_messages")
        .select("content")
        .eq("session_id", session_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    ).data or []
    if not message_rows:
        return "No messages yet"
    preview = _short_text(message_rows[0].get("content"))
    return preview or "No messages yet"


def _ensure_owned_session(session_id: str, user_id: str) -> dict:
    store = get_supabase_store()
    session_rows = (
        store.client.table("chat_sessions")
        .select("*")
        .eq("session_id", session_id)
        .limit(1)
        .execute()
    ).data

    if not session_rows:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

    row = session_rows[0]
    owner_id = _clean_text(row.get("user_id"))
    if owner_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    return row


def _entry_from_session_row(row: dict, *, preview: str | None = None) -> HistoryEntry:
    session_id = _clean_text(row.get("session_id"))
    if not session_id:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Invalid session record.")

    resolved_preview = preview or _latest_preview_for_session(session_id)
    custom_title = _short_text(row.get("custom_title"), limit=48)
    title = custom_title or _short_text(resolved_preview, limit=48) or _session_fallback_title(session_id)
    updated_at = _parse_datetime(row.get("updated_at")) or _parse_datetime(row.get("created_at"))
    return HistoryEntry(
        id=session_id,
        title=title,
        preview=resolved_preview,
        time=_relative_time_label(updated_at),
        is_pinned=bool(row.get("is_pinned")),
    )


@router.get("/chat/history", response_model=List[HistoryEntry])
async def get_chat_history(current_user: dict = Depends(get_current_user_from_cookie)) -> List[HistoryEntry]:
    """
    Fetch all chat sessions for the authenticated user.
    """
    user_id = _clean_text(current_user.get("id"))
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    store = get_supabase_store()
    sessions_response = (
        store.client.table("chat_sessions")
        .select("*")
        .eq("user_id", user_id)
        .order("updated_at", desc=True)
        .limit(50)
        .execute()
    )
    sessions = sessions_response.data or []
    if not sessions:
        return []

    session_ids = [row.get("session_id") for row in sessions if _clean_text(row.get("session_id"))]
    previews_by_session: dict[str, str] = {}

    if session_ids:
        messages_response = (
            store.client.table("chat_messages")
            .select("session_id, role, content, created_at")
            .in_("session_id", session_ids)
            .order("created_at", desc=True)
            .execute()
        )
        for message in messages_response.data or []:
            session_id = _clean_text(message.get("session_id"))
            if not session_id or session_id in previews_by_session:
                continue
            content = _short_text(message.get("content"))
            if content:
                previews_by_session[session_id] = content

    entries: list[HistoryEntry] = []
    for row in sessions:
        session_id = _clean_text(row.get("session_id"))
        if not session_id:
            continue
        preview = previews_by_session.get(session_id) or "No messages yet"
        entries.append(_entry_from_session_row(row, preview=preview))

    entries.sort(key=lambda item: not bool(item.is_pinned))
    return entries


@router.get("/chat/history/{session_id}", response_model=ChatHistorySession)
async def get_chat_session_history(
    session_id: str,
    current_user: dict = Depends(get_current_user_from_cookie),
) -> ChatHistorySession:
    """
    Fetch full message history for one session owned by the authenticated user.
    """
    user_id = _clean_text(current_user.get("id"))
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    store = get_supabase_store()
    session_rows = (
        store.client.table("chat_sessions")
        .select("session_id, user_id, custom_title")
        .eq("session_id", session_id)
        .limit(1)
        .execute()
    ).data

    if not session_rows:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

    owner_id = _clean_text(session_rows[0].get("user_id"))
    if owner_id != user_id:
        # Return 404 instead of 403 to avoid session-id enumeration.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

    messages = (
        store.client.table("chat_messages")
        .select("role, content, created_at")
        .eq("session_id", session_id)
        .order("created_at")
        .execute()
    ).data or []

    turns: list[ChatTurn] = []
    custom_title = _short_text(session_rows[0].get("custom_title"), limit=48)
    title = custom_title or _session_fallback_title(session_id)
    for index, message in enumerate(messages, start=1):
        role = _clean_text(message.get("role"))
        if role not in {"user", "assistant", "system"}:
            role = "assistant"
        content = _clean_text(message.get("content"))
        timestamp = _parse_datetime(message.get("created_at")) or datetime.now(timezone.utc)
        turns.append(
            ChatTurn(
                count=index,
                role=role,
                content=content,
                timestamp=timestamp,
            )
        )
        if role == "user" and content and title == _session_fallback_title(session_id):
            title = _short_text(content, limit=48)

    return ChatHistorySession(session_id=session_id, title=title, turns=turns)


@router.patch("/chat/history/{session_id}", response_model=HistoryEntry)
async def update_chat_session_history(
    session_id: str,
    payload: ChatSessionUpdateRequest,
    current_user: dict = Depends(get_current_user_from_cookie),
    _: None = Depends(require_csrf),
) -> HistoryEntry:
    user_id = _clean_text(current_user.get("id"))
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    existing = _ensure_owned_session(session_id, user_id)

    update_payload: dict = {}
    if payload.title is not None:
        cleaned_title = _clean_text(payload.title)
        update_payload["custom_title"] = cleaned_title or None
    if payload.is_pinned is not None:
        update_payload["is_pinned"] = bool(payload.is_pinned)

    if not update_payload:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update.")

    store = get_supabase_store()
    store.client.table("chat_sessions").update(update_payload).eq("session_id", session_id).eq("user_id", user_id).execute()

    refreshed = _ensure_owned_session(session_id, user_id)
    preview = _latest_preview_for_session(session_id)
    return _entry_from_session_row(refreshed, preview=preview)


@router.delete("/chat/history/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat_session_history(
    session_id: str,
    current_user: dict = Depends(get_current_user_from_cookie),
    _: None = Depends(require_csrf),
) -> None:
    user_id = _clean_text(current_user.get("id"))
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")

    _ensure_owned_session(session_id, user_id)
    store = get_supabase_store()
    store.client.table("chat_messages").delete().eq("session_id", session_id).execute()
    store.client.table("chat_sessions").delete().eq("session_id", session_id).eq("user_id", user_id).execute()
