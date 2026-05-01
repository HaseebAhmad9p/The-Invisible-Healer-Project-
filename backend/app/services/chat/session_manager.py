"""
Unified Session Management Service (single-file merge)

This file merges BOTH versions you shared into ONE consistent implementation.

Key points preserved/merged:
- Session CRUD with Supabase-backed persistence + in-memory cache.
- Session ownership claiming + access control via user_id.
- Persisted columns for follow-up safety, derived-from-symptom flags, and foods/product decisions.
- Unified flow identity:
    - We only allow case_type = NULL or 1.
    - We use `case_1_track` as the single source of guided flow identity:
        "health_issue" | "derived_health_issue" | "symptom"
- Product/remedy/food are no longer guided tracks; those questions are handled by RAG Q&A.
- Supports persisted guided health issue/symptom state + optional in-memory object reload.
- Preserves rebuilding logic:
    - followup_context rebuild for recommendations/follow_up
    - symptom option_queue rebuild when symptom_flow is active
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from ...schemas.chat import ChatTurn
from ...services.storage.supabase_store import get_supabase_store
from ...orchestrator import get_orchestrator
from .text_normalizer import normalize_chat_text

logger = logging.getLogger(__name__)

LEGACY_FOLLOWUP_ENTITY_KEYS = {
    "product_name": "last_mentioned_product",
    "symptom_name": "last_mentioned_symptom",
    "remedy_name": "last_mentioned_remedy",
    "ingredient_name": "last_mentioned_ingredient",
    "food_name": "last_mentioned_food",
}
ALLOWED_CASE_1_TRACKS = {"health_issue", "derived_health_issue", "symptom"}


class SessionAccessError(Exception):
    """Raised when a user tries to access a session they do not own."""


class SessionManager:
    """Manages chat sessions with database persistence and memory cache."""

    def __init__(self):
        self._cache: dict[str, dict] = {}

    # ---------------------------------------------------------------------
    # Session shape
    # ---------------------------------------------------------------------
    @staticmethod
    def _new_runtime_fields() -> dict:
        """Create fresh runtime-only fields that are not fully persisted."""
        return {
            "question_decision_trace": [],
            "excluded_options": [],
            "current_option_qualifier_index": 0,
            "last_opened_item": None,
            "last_mentioned_entities": {},
            "last_mentioned_product": None,
            "last_mentioned_symptom": None,
            "last_mentioned_remedy": None,
            "last_mentioned_ingredient": None,
            "last_mentioned_food": None,
            "last_mentioned_focus": None,
            "last_intent": None,
            "last_intent_confidence": None,
            "last_intent_reason": None,
            "last_intent_evidence": [],
        }

    @staticmethod
    def _ensure_runtime_fields(session: dict) -> None:
        """Backfill runtime-only fields and synchronize follow-up mention helpers."""
        for key, value in SessionManager._new_runtime_fields().items():
            session.setdefault(key, value)

        entities = session.get("last_mentioned_entities") or {}
        if not isinstance(entities, dict):
            entities = {}

        for entity_key, session_key in LEGACY_FOLLOWUP_ENTITY_KEYS.items():
            session_value = (session.get(session_key) or "").strip()
            entity_value = (entities.get(entity_key) or "").strip()
            if session_value:
                entities[entity_key] = session_value
            elif entity_value:
                session[session_key] = entity_value

        if not session.get("last_mentioned_focus"):
            for entity_key in ("product_name", "remedy_name", "food_name", "symptom_name"):
                value = (entities.get(entity_key) or "").strip()
                if value:
                    session["last_mentioned_focus"] = entity_key.replace("_name", "")
                    break

        session["last_mentioned_entities"] = entities

    @staticmethod
    def init_session() -> dict:
        """Create a new empty session structure."""
        session = {
            # Chat history
            "turns": [],
            "created_at": datetime.now(timezone.utc).isoformat(),

            # Ownership
            "user_id": None,

            # IMPORTANT: DB case_type should be either NULL or 1
            "case": None,  # Keep as 1 once a flow starts (or None at creation)
            "state": "initial",

            # Unified guided flow identity:
            # Values: "health_issue" | "derived_health_issue" | "symptom"
            "case_1_track": None,

            # Older flow fields
            "matched_symptoms": [],
            "current_symptom_index": 0,
            "current_question_index": 0,
            "answers": {},

            "health_issue": None,
            "health_issue_id": None,

            # Optional: persist derived HI payload for reload safety
            "derived_health_issue": None,

            "symptoms_to_check": [],
            "confirmed_symptoms": [],

            # Persisted columns (migration 007 + etc.)
            "question_product_decisions": [],
            "foods_to_include": [],
            "foods_to_avoid": [],

            # Derived-from-symptom security flags (persisted)
            "health_issue_copy_from_symptom": False,
            "health_issue_is_derived_from_symptom": False,
            "derived_from_symptom_id": None,

            # Symptom flow (persisted)
            "symptom": None,
            "symptom_id": None,
            "current_option_index": 0,
            "current_option_followup_index": 0,
            "selected_options": [],

            # Legacy info-flow IDs. Kept only so saves clear stale DB values.
            "product": None,
            "product_id": None,
            "remedy": None,
            "remedy_id": None,
            "food": None,
            "food_id": None,

            # Derived / in-memory only
            "option_queue": [],

            # Follow-up safety and quality tracking (persisted)
            "followup_turn_count": 0,
            "followup_question_log": [],
            "followup_repeat_map": {},
            "followup_last_intent": None,
            "followup_last_route": None,
            "followup_closed": False,

            # Follow-up context (in-memory; rebuildable)
            "followup_context": None,
        }
        session.update(SessionManager._new_runtime_fields())
        return session

    # ---------------------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------------------
    @staticmethod
    def _normalize_user_id(user_id: str | None) -> str | None:
        normalized = (user_id or "").strip()
        return normalized or None

    @staticmethod
    def _normalize_case(case_value) -> int | None:
        """
        Enforce DB constraint expectations:
        - Allow only NULL or 1.
        - If any legacy code sets 2/3/etc, coerce to 1.
        """
        if case_value is None:
            return None
        try:
            iv = int(case_value)
        except Exception:
            return 1
        return 1 if iv != 1 else 1

    @staticmethod
    def _normalize_track(track_value) -> str | None:
        t = (track_value or "").strip()
        return t if t in ALLOWED_CASE_1_TRACKS else None

    def _ensure_session_access(self, session_id: str, owner_user_id: str | None, requester_user_id: str | None) -> None:
        normalized_owner = self._normalize_user_id(owner_user_id)
        normalized_requester = self._normalize_user_id(requester_user_id)
        if not normalized_owner:
            return
        if normalized_requester != normalized_owner:
            logger.warning(
                "Blocked chat session access: session_id=%s owner=%s requester=%s",
                session_id,
                normalized_owner,
                normalized_requester,
            )
            raise SessionAccessError("You are not allowed to access this chat session.")

    def _claim_session_owner(self, session_id: str, user_id: str) -> None:
        normalized_user_id = self._normalize_user_id(user_id)
        if not normalized_user_id:
            return
        store = get_supabase_store()
        store.client.table("chat_sessions").update({"user_id": normalized_user_id}).eq("session_id", session_id).is_(
            "user_id",
            "null",
        ).execute()

    # ---------------------------------------------------------------------
    # Read session
    # ---------------------------------------------------------------------
    def get_session(self, session_id: str, user_id: str | None = None) -> dict:
        """
        Get session from cache or database.
        Creates new session if not found.
        """
        normalized_user_id = self._normalize_user_id(user_id)

        # Cache hit
        if session_id in self._cache:
            session = self._cache[session_id]
            self._ensure_runtime_fields(session)
            owner_user_id = self._normalize_user_id(session.get("user_id"))
            self._ensure_session_access(session_id, owner_user_id, normalized_user_id)

            # Claim owner if missing
            if normalized_user_id and not owner_user_id:
                session["user_id"] = normalized_user_id
                try:
                    self._claim_session_owner(session_id, normalized_user_id)
                except Exception as exc:
                    logger.warning("Session owner claim failed for %s: %s", session_id, exc)

            return session

        store = get_supabase_store()

        # DB load
        try:
            response = (
                store.client.table("chat_sessions")
                .select("*")
                .eq("session_id", session_id)
                .limit(1)
                .execute()
            )

            if response.data and len(response.data) > 0:
                db_row = response.data[0]
                db_owner_user_id = self._normalize_user_id(db_row.get("user_id"))
                self._ensure_session_access(session_id, db_owner_user_id, normalized_user_id)

                # Claim owner if missing
                if normalized_user_id and not db_owner_user_id:
                    try:
                        self._claim_session_owner(session_id, normalized_user_id)
                        db_row["user_id"] = normalized_user_id
                        db_owner_user_id = normalized_user_id
                    except Exception as exc:
                        logger.warning("Session owner claim failed for %s: %s", session_id, exc)

                session = self._load_from_db(db_row, session_id, store)
                session["user_id"] = db_owner_user_id
                self._cache[session_id] = session
                logger.info("Session loaded from DB: %s", session_id)
                return session

        except SessionAccessError:
            raise
        except Exception as e:
            logger.error("Session load error: %s", e)

        # Create new in-memory session
        session = self.init_session()
        session["user_id"] = normalized_user_id
        self._ensure_runtime_fields(session)
        self._cache[session_id] = session

        # Create DB row (only fields that exist in your schema)
        try:
            store.client.table("chat_sessions").insert(
                {
                    "session_id": session_id,
                    "user_id": normalized_user_id,
                    "phase": "initial",

                    # IMPORTANT: case_type must be NULL or 1
                    "case_type": None,

                    # Unified track
                    "case_1_track": None,

                    "health_issue_id": None,
                    "derived_health_issue": None,

                    "symptoms_to_check": [],
                    "confirmed_symptoms": [],
                    "current_symptom_index": 0,
                    "current_question_index": 0,
                    "answers": {},
                    "asked_questions": [],
                    "adaptive_mode": False,

                    "question_product_decisions": [],
                    "foods_to_include": [],
                    "foods_to_avoid": [],

                    "health_issue_copy_from_symptom": False,
                    "health_issue_is_derived_from_symptom": False,
                    "derived_from_symptom_id": None,

                    "symptom_id": None,
                    "current_option_index": 0,
                    "current_option_followup_index": 0,
                    "selected_options": [],

                    "product_id": None,
                    "remedy_id": None,
                    "food_id": None,

                    # Follow-up persisted fields
                    "followup_turn_count": 0,
                    "followup_question_log": [],
                    "followup_repeat_map": {},
                    "followup_last_intent": None,
                    "followup_last_route": None,
                    "followup_closed": False,
                    "last_intent": None,
                    "last_intent_confidence": None,
                    "last_intent_reason": None,
                    "last_intent_evidence": [],
                }
            ).execute()
            logger.info("Session created: %s", session_id)
        except Exception as e:
            logger.error("Session create error: %s", e)

        return session

    # ---------------------------------------------------------------------
    # DB -> memory reconstruction
    # ---------------------------------------------------------------------
    def _load_from_db(self, db_session: dict, session_id: str, store) -> dict:
        """Reconstruct session from database record."""
        orchestrator = get_orchestrator()

        normalized_track = self._normalize_track(db_session.get("case_1_track"))
        normalized_case = self._normalize_case(db_session.get("case_type")) if normalized_track else None

        session = {
            "turns": [],
            "created_at": db_session.get("created_at"),
            "user_id": db_session.get("user_id"),

            "case": normalized_case,
            "state": db_session.get("phase", "initial"),

            "case_1_track": normalized_track,

            "matched_symptoms": [],
            "current_symptom_index": db_session.get("current_symptom_index", 0) or 0,
            "current_question_index": db_session.get("current_question_index", 0) or 0,
            "answers": db_session.get("answers", {}) or {},

            "health_issue": None,
            "health_issue_id": db_session.get("health_issue_id"),
            "derived_health_issue": db_session.get("derived_health_issue"),

            "symptoms_to_check": [],
            "confirmed_symptoms": [],

            "question_product_decisions": db_session.get("question_product_decisions", []) or [],
            "foods_to_include": db_session.get("foods_to_include", []) or [],
            "foods_to_avoid": db_session.get("foods_to_avoid", []) or [],

            "health_issue_copy_from_symptom": bool(db_session.get("health_issue_copy_from_symptom") or False),
            "health_issue_is_derived_from_symptom": bool(db_session.get("health_issue_is_derived_from_symptom") or False),
            "derived_from_symptom_id": db_session.get("derived_from_symptom_id"),

            "symptom": None,
            "symptom_id": db_session.get("symptom_id"),
            "current_option_index": db_session.get("current_option_index", 0) or 0,
            "current_option_followup_index": db_session.get("current_option_followup_index", 0) or 0,
            "selected_options": db_session.get("selected_options", []) or [],

            "product": None,
            "product_id": None,
            "remedy": None,
            "remedy_id": None,
            "food": None,
            "food_id": None,

            "option_queue": [],

            "followup_turn_count": int(db_session.get("followup_turn_count") or 0),
            "followup_question_log": db_session.get("followup_question_log", []) or [],
            "followup_repeat_map": db_session.get("followup_repeat_map", {}) or {},
            "followup_last_intent": db_session.get("followup_last_intent"),
            "followup_last_route": db_session.get("followup_last_route"),
            "followup_closed": bool(db_session.get("followup_closed") or False),
            "last_intent": db_session.get("last_intent"),
            "last_intent_confidence": db_session.get("last_intent_confidence"),
            "last_intent_reason": db_session.get("last_intent_reason"),
            "last_intent_evidence": db_session.get("last_intent_evidence", []) or [],

            "followup_context": None,
        }
        self._ensure_runtime_fields(session)

        # ------------------------------------------------------------
        # confirmed_symptoms: stored as TEXT[] of symptom IDs
        # Also: attach any saved user_context from answers[symptom_id]
        # ------------------------------------------------------------
        confirmed_ids = db_session.get("confirmed_symptoms", []) or []
        symptoms_map: dict[str, dict] = {}
        if confirmed_ids:
            symptoms = orchestrator.get_dataset("symptoms") or []
            symptoms_map = {s.get("id"): s for s in symptoms if s.get("id")}
            out_confirmed: list[dict] = []
            for sid in confirmed_ids:
                sym = symptoms_map.get(sid)
                if not sym:
                    continue
                sym_copy = dict(sym)
                ans = (session.get("answers") or {}).get(sid) or {}
                if isinstance(ans, dict) and ans.get("user_context"):
                    sym_copy["user_context"] = ans.get("user_context")
                out_confirmed.append(sym_copy)
            session["confirmed_symptoms"] = out_confirmed

        # symptoms_to_check: stored as TEXT[] of symptom IDs
        symptom_ids = db_session.get("symptoms_to_check", []) or []
        if symptom_ids:
            if not symptoms_map:
                symptoms = orchestrator.get_dataset("symptoms") or []
                symptoms_map = {s.get("id"): s for s in symptoms if s.get("id")}
            session["symptoms_to_check"] = [symptoms_map[sid] for sid in symptom_ids if sid in symptoms_map]

        # ------------------------------------------------------------
        # Load health issue object
        # - supports derived_hi_from_symptom:<sid> pseudo IDs
        # ------------------------------------------------------------
        hi_id = session.get("health_issue_id")
        if hi_id:
            hi_id_str = str(hi_id)
            if hi_id_str.startswith("derived_hi_from_symptom:"):
                # Prefer persisted derived payload
                if isinstance(session.get("derived_health_issue"), dict):
                    session["health_issue"] = session["derived_health_issue"]
                else:
                    derived_sid = session.get("derived_from_symptom_id") or hi_id_str.split(":", 1)[-1]
                    session["health_issue"] = {
                        "id": hi_id_str,
                        "name": "Derived concern",
                        "overview": "Derived from symptom mention.",
                        "copy_from_symptom": True,
                        "derived_from": {"type": "symptom", "symptom_id": derived_sid},
                        "red_flag_ids": [],
                    }
            else:
                issue = orchestrator.get_by_id("health_issues", hi_id)
                if issue:
                    session["health_issue"] = issue

        # Load symptom object
        if session.get("symptom_id"):
            sym = orchestrator.get_by_id("symptoms", session["symptom_id"])
            if sym:
                session["symptom"] = sym

        # Rebuild option_queue for symptom_flow
        if session.get("symptom"):
            try:
                from .case_1_handler.symptom_flow import _build_option_queue_from_symptom
                session["option_queue"] = _build_option_queue_from_symptom(session["symptom"])
            except Exception as exc:
                logger.warning("Could not rebuild option_queue for session %s: %s", session_id, exc)
                session["option_queue"] = []

        # Load chat messages
        try:
            messages_response = (
                store.client.table("chat_messages")
                .select("*")
                .eq("session_id", session_id)
                .order("created_at")
                .execute()
            )
            if messages_response.data:
                for msg in messages_response.data:
                    turn = ChatTurn(
                        count=0,
                        role=msg["role"],
                        content=(
                            normalize_chat_text(msg.get("content"))
                            if msg.get("role") == "assistant"
                            else msg.get("content")
                        ),
                        timestamp=(
                            datetime.fromisoformat(msg["created_at"].replace("Z", "+00:00"))
                            if msg.get("created_at")
                            else datetime.now(timezone.utc)
                        ),
                    )
                    session["turns"].append(turn)
        except Exception as exc:
            logger.warning("Could not load chat messages for session %s: %s", session_id, exc)

        # Rebuild followup_context if needed (not persisted)
        if session.get("state") in {"recommendations", "follow_up"}:
            try:
                # Updated import after refactoring
                from .recommendation.followup_context import build_followup_context
                session["followup_context"] = build_followup_context(session)
            except Exception:
                logger.warning("Could not rebuild followup context on session load")

        return session

    # ---------------------------------------------------------------------
    # Save session
    # ---------------------------------------------------------------------
    def save_session(self, session_id: str, session: dict, user_id: str | None = None) -> None:
        """Save session state to database."""
        store = get_supabase_store()

        try:
            self._ensure_runtime_fields(session)
            normalized_user_id = self._normalize_user_id(user_id)
            owner_user_id = self._normalize_user_id(session.get("user_id"))

            if owner_user_id and normalized_user_id and owner_user_id != normalized_user_id:
                raise SessionAccessError("Cannot overwrite chat session owner.")
            if normalized_user_id and not owner_user_id:
                owner_user_id = normalized_user_id
                session["user_id"] = normalized_user_id

            symptom_ids = [s.get("id") for s in session.get("symptoms_to_check", []) if isinstance(s, dict) and s.get("id")]
            confirmed_ids = [s.get("id") for s in session.get("confirmed_symptoms", []) if isinstance(s, dict) and s.get("id")]

            # Enforce case_type = NULL or 1 (never 2/3)
            normalized_case = self._normalize_case(session.get("case"))

            # Unified guided track
            normalized_track = self._normalize_track(session.get("case_1_track"))
            logger.info(f"Saving session {session_id} with case_1_track = {normalized_track}")

            # If any track is set and case is NULL, lock case to 1
            if normalized_track and normalized_case is None:
                normalized_case = 1
                session["case"] = 1

            db_data = {
                "user_id": owner_user_id,
                "phase": session.get("state", "initial"),

                # IMPORTANT:
                "case_type": normalized_case,

                # Unified track:
                "case_1_track": normalized_track,

                "health_issue_id": session.get("health_issue_id"),
                "derived_health_issue": session.get("derived_health_issue"),

                "symptoms_to_check": symptom_ids,
                "confirmed_symptoms": confirmed_ids,
                "current_symptom_index": session.get("current_symptom_index", 0),
                "current_question_index": session.get("current_question_index", 0),
                "answers": session.get("answers", {}) or {},

                "question_product_decisions": session.get("question_product_decisions", []) or [],
                "foods_to_include": session.get("foods_to_include", []) or [],
                "foods_to_avoid": session.get("foods_to_avoid", []) or [],

                "health_issue_copy_from_symptom": bool(session.get("health_issue_copy_from_symptom") or False),
                "health_issue_is_derived_from_symptom": bool(session.get("health_issue_is_derived_from_symptom") or False),
                "derived_from_symptom_id": session.get("derived_from_symptom_id"),

                "symptom_id": session.get("symptom_id"),
                "current_option_index": session.get("current_option_index", 0),
                "current_option_followup_index": session.get("current_option_followup_index", 0),
                "selected_options": session.get("selected_options", []) or [],

                "product_id": None,
                "remedy_id": None,
                "food_id": None,

                # Follow-up persisted fields
                "followup_turn_count": int(session.get("followup_turn_count") or 0),
                "followup_question_log": session.get("followup_question_log", []) or [],
                "followup_repeat_map": session.get("followup_repeat_map", {}) or {},
                "followup_last_intent": session.get("followup_last_intent"),
                "followup_last_route": session.get("followup_last_route"),
                "followup_closed": bool(session.get("followup_closed") or False),
                "last_intent": session.get("last_intent"),
                "last_intent_confidence": session.get("last_intent_confidence"),
                "last_intent_reason": session.get("last_intent_reason"),
                "last_intent_evidence": session.get("last_intent_evidence", []) or [],
            }

            store.client.table("chat_sessions").upsert(
                {"session_id": session_id, **db_data},
                on_conflict="session_id",
            ).execute()
            self._cache[session_id] = session

        except SessionAccessError:
            raise
        except Exception as e:
            logger.error("Session save error: %s", e)

    # ---------------------------------------------------------------------
    # Save message
    # ---------------------------------------------------------------------
    def save_message(self, session_id: str, role: str, content: str) -> None:
        """Save a chat message to database."""
        store = get_supabase_store()
        try:
            payload_content = normalize_chat_text(content) if role == "assistant" else content
            store.client.table("chat_messages").insert(
                {"session_id": session_id, "role": role, "content": payload_content}
            ).execute()
        except Exception as e:
            logger.error("Message save error: %s", e)

    # ---------------------------------------------------------------------
    # Clear / reset
    # ---------------------------------------------------------------------
    def clear_session(self, session_id: str) -> bool:
        """Clear a session from cache and database."""
        store = get_supabase_store()

        if session_id in self._cache:
            del self._cache[session_id]

        try:
            store.client.table("chat_messages").delete().eq("session_id", session_id).execute()
            store.client.table("chat_sessions").delete().eq("session_id", session_id).execute()
            return True
        except Exception as e:
            logger.error("Session clear error: %s", e)
            return False

    def reset_session(self, session_id: str, keep_case: bool = True) -> dict:
        """Reset a session to initial state."""
        old_session = self._cache.get(session_id, {})
        case = old_session.get("case") if keep_case else None
        owner_user_id = old_session.get("user_id")

        new_session = self.init_session()

        # keep_case only means keep "case=1" if it was already set
        new_session["case"] = self._normalize_case(case) if keep_case else None
        new_session["user_id"] = owner_user_id

        self._cache[session_id] = new_session
        self.save_session(session_id, new_session, user_id=owner_user_id)

        return new_session

    def get_cache(self) -> dict[str, dict]:
        """Get the session cache (for backwards compatibility)."""
        return self._cache


_session_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    """Get the singleton session manager instance."""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
