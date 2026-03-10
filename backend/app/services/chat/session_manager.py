"""
Session management service.

Handles session CRUD operations with database-backed storage and in-memory caching.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

from ...schemas.chat import ChatTurn
from ...services.storage.supabase_store import get_supabase_store
from ...orchestrator import get_orchestrator

logger = logging.getLogger(__name__)


class SessionAccessError(Exception):
    """Raised when a user tries to access a session they do not own."""


class SessionManager:
    """Manages chat sessions with database persistence and memory cache."""

    def __init__(self):
        self._cache: dict[str, dict] = {}

    @staticmethod
    def init_session() -> dict:
        """Create a new empty session structure."""
        return {
            "turns": [],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "user_id": None,
            "case": None,  # 1 = knows health issue, 2 = needs diagnosis
            "state": "initial",
            "matched_symptoms": [],
            "current_symptom_index": 0,
            "current_question_index": 0,
            "answers": {},
            "health_issue": None,
            "health_issue_id": None,
            "symptoms_to_check": [],
            "confirmed_symptoms": [],
            # Persisted columns (new)
            "question_product_decisions": [],
            "foods_to_include": [],
            "foods_to_avoid": [],
            # ✅ NEW: derived-from-symptom security flags (persisted)
            "health_issue_copy_from_symptom": False,
            "health_issue_is_derived_from_symptom": False,
            "derived_from_symptom_id": None,
            # Follow-up safety and quality tracking
            "followup_turn_count": 0,
            "followup_question_log": [],
            "followup_repeat_map": {},
            "followup_last_intent": None,
            "followup_last_route": None,
            "followup_closed": False,
        }

    @staticmethod
    def _normalize_user_id(user_id: str | None) -> str | None:
        normalized = (user_id or "").strip()
        return normalized or None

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

    def get_session(self, session_id: str, user_id: str | None = None) -> dict:
        """
        Get session from cache or database.
        Creates new session if not found.
        """
        normalized_user_id = self._normalize_user_id(user_id)

        if session_id in self._cache:
            session = self._cache[session_id]
            owner_user_id = self._normalize_user_id(session.get("user_id"))
            self._ensure_session_access(session_id, owner_user_id, normalized_user_id)
            if normalized_user_id and not owner_user_id:
                session["user_id"] = normalized_user_id
                try:
                    self._claim_session_owner(session_id, normalized_user_id)
                except Exception as exc:
                    logger.warning("Session owner claim failed for %s: %s", session_id, exc)
            return session

        store = get_supabase_store()

        # Try DB load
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

        # Create new session in memory
        session = self.init_session()
        session["user_id"] = normalized_user_id
        self._cache[session_id] = session

        # Create DB row (only fields that exist in your schema)
        try:
            store.client.table("chat_sessions").insert(
                {
                    "session_id": session_id,
                    "user_id": normalized_user_id,
                    "phase": "initial",
                    "case_type": None,
                    "health_issue_id": None,
                    "symptoms_to_check": [],
                    "confirmed_symptoms": [],
                    "current_symptom_index": 0,
                    "current_question_index": 0,
                    "answers": {},
                    "asked_questions": [],
                    "adaptive_mode": False,
                    # ✅ New columns (from migration 007)
                    "question_product_decisions": [],
                    "foods_to_include": [],
                    "foods_to_avoid": [],
                    # ✅ NEW: derived-from-symptom security flags
                    "health_issue_copy_from_symptom": False,
                    "health_issue_is_derived_from_symptom": False,
                    "derived_from_symptom_id": None,
                    "followup_turn_count": 0,
                    "followup_question_log": [],
                    "followup_repeat_map": {},
                    "followup_last_intent": None,
                    "followup_last_route": None,
                    "followup_closed": False,
                }
            ).execute()
            logger.info("Session created: %s", session_id)
        except Exception as e:
            logger.error("Session create error: %s", e)

        return session

    def _load_from_db(self, db_session: dict, session_id: str, store) -> dict:
        """Reconstruct session from database record."""
        orchestrator = get_orchestrator()

        session = {
            "turns": [],
            "created_at": db_session.get("created_at"),
            "user_id": db_session.get("user_id"),
            "case": db_session.get("case_type"),
            "state": db_session.get("phase", "initial"),
            "matched_symptoms": [],
            "current_symptom_index": db_session.get("current_symptom_index", 0),
            "current_question_index": db_session.get("current_question_index", 0),
            "answers": db_session.get("answers", {}) or {},
            "health_issue": None,
            "health_issue_id": db_session.get("health_issue_id"),
            "symptoms_to_check": [],
            "confirmed_symptoms": [],
            # ✅ persisted columns
            "question_product_decisions": db_session.get("question_product_decisions", []) or [],
            "foods_to_include": db_session.get("foods_to_include", []) or [],
            "foods_to_avoid": db_session.get("foods_to_avoid", []) or [],
            # ✅ NEW: derived-from-symptom security flags (persisted)
            "health_issue_copy_from_symptom": bool(db_session.get("health_issue_copy_from_symptom") or False),
            "health_issue_is_derived_from_symptom": bool(db_session.get("health_issue_is_derived_from_symptom") or False),
            "derived_from_symptom_id": db_session.get("derived_from_symptom_id"),
            "followup_turn_count": int(db_session.get("followup_turn_count") or 0),
            "followup_question_log": db_session.get("followup_question_log", []) or [],
            "followup_repeat_map": db_session.get("followup_repeat_map", {}) or {},
            "followup_last_intent": db_session.get("followup_last_intent"),
            "followup_last_route": db_session.get("followup_last_route"),
            "followup_closed": bool(db_session.get("followup_closed") or False),
        }

        # confirmed_symptoms: stored as TEXT[] of symptom IDs
        confirmed_ids = db_session.get("confirmed_symptoms", []) or []
        symptoms_map: dict[str, dict] = {}
        if confirmed_ids:
            symptoms = orchestrator.get_dataset("symptoms") or []
            symptoms_map = {s.get("id"): s for s in symptoms if s.get("id")}
            session["confirmed_symptoms"] = [symptoms_map[sid] for sid in confirmed_ids if sid in symptoms_map]

        # symptoms_to_check: stored as TEXT[] of symptom IDs
        symptom_ids = db_session.get("symptoms_to_check", []) or []
        if symptom_ids:
            if not symptoms_map:
                symptoms = orchestrator.get_dataset("symptoms") or []
                symptoms_map = {s.get("id"): s for s in symptoms if s.get("id")}
            session["symptoms_to_check"] = [symptoms_map[sid] for sid in symptom_ids if sid in symptoms_map]

        # Load health issue object if ID exists
        if session["health_issue_id"]:
            issue = orchestrator.get_by_id("health_issues", session["health_issue_id"])
            if issue:
                session["health_issue"] = issue
                # NOTE: you are now persisting foods in chat_sessions, so we do NOT overwrite them from health_issue here.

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
                        content=msg["content"],
                        timestamp=(
                            datetime.fromisoformat(msg["created_at"].replace("Z", "+00:00"))
                            if msg.get("created_at")
                            else datetime.now(timezone.utc)
                        ),
                    )
                    session["turns"].append(turn)
        except Exception as exc:
            logger.warning("Could not load chat messages for session %s: %s", session_id, exc)

        # Rebuild followup context if needed (not persisted)
        if session["state"] in {"recommendations", "follow_up"}:
            try:
                from .recommendation.builder import build_followup_context
                session["followup_context"] = build_followup_context(session)
            except Exception:
                logger.warning("Could not rebuild followup context on session load")

        return session

    def save_session(self, session_id: str, session: dict, user_id: str | None = None) -> None:
        """Save session state to database."""
        store = get_supabase_store()

        try:
            normalized_user_id = self._normalize_user_id(user_id)
            owner_user_id = self._normalize_user_id(session.get("user_id"))
            if owner_user_id and normalized_user_id and owner_user_id != normalized_user_id:
                raise SessionAccessError("Cannot overwrite chat session owner.")
            if normalized_user_id and not owner_user_id:
                owner_user_id = normalized_user_id
                session["user_id"] = normalized_user_id

            symptom_ids = [s.get("id") for s in session.get("symptoms_to_check", []) if s.get("id")]
            confirmed_ids = [s.get("id") for s in session.get("confirmed_symptoms", []) if s.get("id")]

            db_data = {
                "user_id": owner_user_id,
                "phase": session.get("state", "initial"),
                "case_type": session.get("case"),
                "health_issue_id": session.get("health_issue_id"),
                "symptoms_to_check": symptom_ids,
                "confirmed_symptoms": confirmed_ids,
                "current_symptom_index": session.get("current_symptom_index", 0),
                "current_question_index": session.get("current_question_index", 0),
                "answers": session.get("answers", {}) or {},
                # ✅ persisted columns
                "question_product_decisions": session.get("question_product_decisions", []) or [],
                "foods_to_include": session.get("foods_to_include", []) or [],
                "foods_to_avoid": session.get("foods_to_avoid", []) or [],
                # ✅ NEW: derived-from-symptom security flags (persisted)
                "health_issue_copy_from_symptom": bool(session.get("health_issue_copy_from_symptom") or False),
                "health_issue_is_derived_from_symptom": bool(session.get("health_issue_is_derived_from_symptom") or False),
                "derived_from_symptom_id": session.get("derived_from_symptom_id"),
                "followup_turn_count": int(session.get("followup_turn_count") or 0),
                "followup_question_log": session.get("followup_question_log", []) or [],
                "followup_repeat_map": session.get("followup_repeat_map", {}) or {},
                "followup_last_intent": session.get("followup_last_intent"),
                "followup_last_route": session.get("followup_last_route"),
                "followup_closed": bool(session.get("followup_closed") or False),
            }

            store.client.table("chat_sessions").upsert(
                {"session_id": session_id, **db_data},
                on_conflict="session_id",
            ).execute()

        except SessionAccessError:
            raise
        except Exception as e:
            logger.error("Session save error: %s", e)

    def save_message(self, session_id: str, role: str, content: str) -> None:
        """Save a chat message to database."""
        store = get_supabase_store()
        try:
            store.client.table("chat_messages").insert(
                {"session_id": session_id, "role": role, "content": content}
            ).execute()
        except Exception as e:
            logger.error("Message save error: %s", e)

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
        new_session["case"] = case
        new_session["user_id"] = owner_user_id

        self._cache[session_id] = new_session
        self.save_session(session_id, new_session)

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
