"""
Supabase storage module - replaces JsonStore for database operations.
"""
from __future__ import annotations

import time
import logging
from datetime import datetime, timezone
from typing import Any, Optional
from supabase import Client
import httpx

from ...core.database import get_supabase_client
from ...orchestrator.datasets import DATASET_REGISTRY

logger = logging.getLogger(__name__)

def _with_retry(func, max_retries: int = 3, base_delay: float = 0.5):
    """Execute a function with exponential backoff retry on transient errors."""
    last_error = None
    for attempt in range(max_retries):
        try:
            return func()
        except (httpx.ReadError, httpx.ConnectError, httpx.TimeoutException) as e:
            last_error = e
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                time.sleep(delay)
            continue
    raise last_error


# Entity type to table name mapping
ENTITY_TABLE_MAP = {
    "health_issues": "health_issues",
    "symptoms": "symptoms",
    "questions": "questions",
    "remedies": "remedies",
    "products": "products",
    "categories": "categories",
    "red_flags": "red_flags",
    "foods": "foods",
    "health_issue_foods": "health_issue_foods",
    "food_categories": "food_categories",
    "blog_posts": "blog_posts",
    "videos": "videos",
    "doctors": "doctors",
    "consultation_requests": "consultation_requests",
    "symptom_foods": "symptom_foods",   # <-- add this line
}

# Entity types that use timestamps (created_at/updated_at) instead of Metadata
TIMESTAMP_ENTITIES = {"doctors", "consultation_requests"}

# Link types and their corresponding tables
LINK_TABLE_MAP = {
    "disease_symptoms.json": "disease_symptoms",
    "food_symptoms.json": "food_symptoms",
    "health_issue_foods.json": "health_issue_foods",
}


class SupabaseStore:
    """Database store using Supabase/PostgreSQL."""

    def __init__(self, client: Optional[Client] = None) -> None:
        self._client = client

    @property
    def client(self) -> Client:
        if self._client is None:
            self._client = get_supabase_client()
        return self._client

    def _get_table_name(self, entity_type: str) -> str:
        """Get the database table name for an entity type."""
        if entity_type not in ENTITY_TABLE_MAP:
            raise ValueError(f"Unknown entity type: {entity_type}")
        return ENTITY_TABLE_MAP[entity_type]

    def _is_orchestrated_entity(self, entity_type: str) -> bool:
        return entity_type in ENTITY_TABLE_MAP and entity_type in DATASET_REGISTRY

    def _get_orchestrator(self):
        from ...orchestrator import get_orchestrator

        return get_orchestrator()

    def _invalidate_cache(self, dataset_name: str) -> None:
        try:
            from ...orchestrator import get_orchestrator

            get_orchestrator().invalidate_dataset(dataset_name)
        except Exception as exc:
            logger.warning("Cache invalidation failed for %s: %s", dataset_name, exc)

    def _to_db_format(self, entity_type: str, data: dict[str, Any]) -> dict[str, Any]:
        """Convert entity data to database format."""
        db_data = dict(data)

        # Handle metadata conversion for entities that use Metadata pattern
        if entity_type not in TIMESTAMP_ENTITIES and "metadata" in db_data:
            metadata = db_data.pop("metadata")
            db_data["version"] = metadata.get("version", 1)
            # updated_at is handled by database trigger

        # For timestamp entities, preserve created_at/updated_at as-is
        # (they are managed by the route or database trigger)

        # Convert arrays for PostgreSQL
        array_fields = {
            "symptoms": ["patient_phrases", "synonyms"],
            "health_issues": ["aliases", "red_flag_ids", "baseline_product_ids", "baseline_remedy_ids"],
            "products": ["warnings", "image_urls"],
            "remedies": ["warnings"],
            "questions": ["choices"],
            "foods": ["benefits", "risks", "tags", "aliases"],
            # Content & Professionals
            "blog_posts": ["tags", "health_issue_ids", "symptom_ids", "food_ids", "product_ids", "remedy_ids"],
            "videos": ["tags", "health_issue_ids", "symptom_ids"],
            "doctors": ["specialty_category_ids", "health_issue_ids", "languages", "consultation_modes"],
            "consultation_requests": ["symptom_ids"],
        }

        if entity_type in array_fields:
            for field in array_fields[entity_type]:
                if field in db_data and db_data[field] is None:
                    db_data[field] = []

        return db_data

    def _from_db_format(self, entity_type: str, data: dict[str, Any]) -> dict[str, Any]:
        """Convert database data to entity format."""
        if data is None:
            return None

        entity_data = dict(data)

        # For timestamp entities (doctors, consultations), preserve created_at/updated_at
        if entity_type in TIMESTAMP_ENTITIES:
            # Keep created_at and updated_at as-is, no metadata conversion
            return entity_data

        # For metadata entities, reconstruct metadata from version and updated_at
        version = entity_data.pop("version", 1)
        created_at = entity_data.pop("created_at", None)
        updated_at = entity_data.pop("updated_at", None)

        entity_data["metadata"] = {
            "version": version,
            "last_updated": updated_at or created_at or datetime.now(timezone.utc).isoformat(),
        }

        return entity_data

    def list_entities(self, entity_type: str) -> list[dict[str, Any]]:
        """List all entities of a given type."""
        if self._is_orchestrated_entity(entity_type):
            dataset = self._get_orchestrator().get_dataset(entity_type)
            return [self._from_db_format(entity_type, item) for item in dataset]
        table = self._get_table_name(entity_type)
        response = _with_retry(lambda: self.client.table(table).select("*").execute())
        return [self._from_db_format(entity_type, item) for item in response.data]

    def list_entity_ids(self, entity_type: str) -> set[str]:
        """List all entity IDs of a given type."""
        if self._is_orchestrated_entity(entity_type):
            dataset = self._get_orchestrator().get_dataset(entity_type)
            definition = DATASET_REGISTRY.get(entity_type)
            id_field = definition.id_field if definition else "id"
            return {item.get(id_field) for item in dataset if item.get(id_field)}
        table = self._get_table_name(entity_type)
        response = _with_retry(lambda: self.client.table(table).select("id").execute())
        return {item["id"] for item in response.data}

    def read_entity(self, entity_type: str, entity_id: str) -> dict[str, Any] | None:
        """Read a single entity by ID."""
        if self._is_orchestrated_entity(entity_type):
            item = self._get_orchestrator().get_by_id(entity_type, entity_id)
            return self._from_db_format(entity_type, item) if item else None
        table = self._get_table_name(entity_type)
        response = _with_retry(lambda: self.client.table(table).select("*").eq("id", entity_id).execute())
        if not response.data:
            return None
        return self._from_db_format(entity_type, response.data[0])

    def create_entity(self, entity_type: str, entity_id: str, payload: dict[str, Any]) -> None:
        """Create a new entity."""
        table = self._get_table_name(entity_type)
        db_data = self._to_db_format(entity_type, payload)
        db_data["id"] = entity_id
        self.client.table(table).insert(db_data).execute()
        self._invalidate_cache(entity_type)

    def update_entity(self, entity_type: str, entity_id: str, payload: dict[str, Any]) -> None:
        """Update an existing entity."""
        table = self._get_table_name(entity_type)
        db_data = self._to_db_format(entity_type, payload)
        # Remove id from update payload
        db_data.pop("id", None)
        self.client.table(table).update(db_data).eq("id", entity_id).execute()
        self._invalidate_cache(entity_type)

    def delete_entity(self, entity_type: str, entity_id: str) -> None:
        """Delete an entity."""
        table = self._get_table_name(entity_type)
        self.client.table(table).delete().eq("id", entity_id).execute()
        self._invalidate_cache(entity_type)

    def _insert_disease_symptom_links(self, links: list[dict[str, Any]]) -> None:
        """Insert disease_symptoms rows."""
        if not links:
            return
        self.client.table("disease_symptoms").insert(links).execute()

    # ============================================
    # Link operations (disease_symptoms)
    # ============================================

    def read_links(self, filename: str) -> list[dict[str, Any]]:
        """Read link records."""
        if filename == "disease_symptoms.json":
            return self._get_orchestrator().get_dataset("disease_symptoms")
        elif filename == "food_symptoms.json":
            return self._get_orchestrator().get_dataset("food_symptoms")
        elif filename == "health_issue_foods.json":
            return self._get_orchestrator().get_dataset("health_issue_foods")
        # For deprecated link files, return empty list
        return []

    def write_links(self, filename: str, payload: list[dict[str, Any]]) -> None:
        """Write link records (replace all for a parent entity)."""
        if filename == "disease_symptoms.json":
            if not payload:
                # No links remain anywhere; clear table
                self.client.table("disease_symptoms").delete().neq("id", "").execute()
                self._invalidate_cache("disease_symptoms")
                return
            # Delete existing and insert new for disease_symptoms
            disease_ids = set(link.get("disease_id") for link in payload if link.get("disease_id"))
            for disease_id in disease_ids:
                self.client.table("disease_symptoms").delete().eq("disease_id", disease_id).execute()
            if payload:
                cleaned = []
                for link in payload:
                    item = dict(link)
                    item.pop("id", None)
                    cleaned.append(item)
                self._insert_disease_symptom_links(cleaned)
            self._invalidate_cache("disease_symptoms")

        elif filename == "food_symptoms.json":
            if not payload:
                # No links remain anywhere; clear table
                self.client.table("food_symptoms").delete().neq("id", "").execute()
                self._invalidate_cache("food_symptoms")
                return
            # Delete existing and insert new for food_symptoms
            food_ids = set(link.get("food_id") for link in payload if link.get("food_id"))
            for food_id in food_ids:
                self.client.table("food_symptoms").delete().eq("food_id", food_id).execute()
            if payload:
                cleaned = []
                for link in payload:
                    item = dict(link)
                    item.pop("id", None)
                    cleaned.append(item)
                self.client.table("food_symptoms").insert(cleaned).execute()
            self._invalidate_cache("food_symptoms")

        elif filename == "health_issue_foods.json":
            if not payload:
                # No links remain anywhere; clear table
                self.client.table("health_issue_foods").delete().neq("id", "").execute()
                self._invalidate_cache("health_issue_foods")
                return
            # Delete existing and insert new for health_issue_foods
            health_issue_ids = set(link.get("health_issue_id") for link in payload if link.get("health_issue_id"))
            for hi_id in health_issue_ids:
                self.client.table("health_issue_foods").delete().eq("health_issue_id", hi_id).execute()
            if payload:
                cleaned = []
                for link in payload:
                    item = dict(link)
                    item.pop("id", None)
                    cleaned.append(item)
                self.client.table("health_issue_foods").insert(cleaned).execute()
            self._invalidate_cache("health_issue_foods")

    def get_links_for_disease(self, disease_id: str) -> list[dict[str, Any]]:
        """Get all symptom links for a disease."""
        response = _with_retry(
            lambda: self.client.table("disease_symptoms")
            .select("*")
            .eq("disease_id", disease_id)
            .execute()
        )
        return response.data

    def replace_disease_links(self, disease_id: str, links: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Replace all symptom links for a disease."""
        # Delete existing links
        self.client.table("disease_symptoms").delete().eq("disease_id", disease_id).execute()

        if not links:
            self._invalidate_cache("disease_symptoms")
            return []

        # Add disease_id to each link and insert
        db_links = []
        for link in links:
            db_link = dict(link)
            db_link["disease_id"] = disease_id
            # Remove id field if present (will be auto-generated)
            db_link.pop("id", None)
            db_links.append(db_link)

        if db_links:
            self._insert_disease_symptom_links(db_links)

        self._invalidate_cache("disease_symptoms")
        return self.get_links_for_disease(disease_id)

    # ============================================
    # Chat session operations
    # ============================================

    def get_chat_session(self, session_id: str) -> dict[str, Any] | None:
        """Get a chat session by ID."""
        response = _with_retry(
            lambda: self.client.table("chat_sessions")
            .select("*")
            .eq("session_id", session_id)
            .execute()
        )
        return response.data[0] if response.data else None

    def create_chat_session(self, session_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Create a new chat session."""
        session_data = {
            "session_id": session_id,
            **data,
        }
        response = self.client.table("chat_sessions").insert(session_data).execute()
        return response.data[0] if response.data else session_data

    def update_chat_session(self, session_id: str, data: dict[str, Any]) -> None:
        """Update an existing chat session."""
        self.client.table("chat_sessions").update(data).eq("session_id", session_id).execute()

    def delete_chat_session(self, session_id: str) -> None:
        """Delete a chat session and its messages."""
        self.client.table("chat_messages").delete().eq("session_id", session_id).execute()
        self.client.table("chat_sessions").delete().eq("session_id", session_id).execute()

    def add_chat_message(self, session_id: str, role: str, content: str) -> dict[str, Any]:
        """Add a message to a chat session."""
        message = {
            "session_id": session_id,
            "role": role,
            "content": content,
        }
        response = self.client.table("chat_messages").insert(message).execute()
        return response.data[0] if response.data else message

    def get_chat_messages(self, session_id: str) -> list[dict[str, Any]]:
        """Get all messages for a chat session."""
        response = _with_retry(
            lambda: self.client.table("chat_messages")
            .select("*")
            .eq("session_id", session_id)
            .order("created_at")
            .execute()
        )
        return response.data

    # ============================================
    # Food-specific link operations
    # ============================================

    def get_links_for_food(self, food_id: str) -> list[dict[str, Any]]:
        """Get all symptom links for a food."""
        response = _with_retry(
            lambda: self.client.table("food_symptoms")
            .select("*")
            .eq("food_id", food_id)
            .execute()
        )
        return response.data

    def replace_food_symptom_links(self, food_id: str, links: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Replace all symptom links for a food."""
        self.client.table("food_symptoms").delete().eq("food_id", food_id).execute()

        if not links:
            self._invalidate_cache("food_symptoms")
            return []

        db_links = []
        for link in links:
            db_link = dict(link)
            db_link["food_id"] = food_id
            db_link.pop("id", None)
            db_links.append(db_link)

        if db_links:
            self.client.table("food_symptoms").insert(db_links).execute()

        self._invalidate_cache("food_symptoms")
        return self.get_links_for_food(food_id)

    def get_foods_for_health_issue(self, health_issue_id: str) -> list[dict[str, Any]]:
        """Get all food links for a health issue."""
        response = _with_retry(
            lambda: self.client.table("health_issue_foods")
            .select("*")
            .eq("health_issue_id", health_issue_id)
            .execute()
        )
        return response.data

    def replace_health_issue_food_links(
        self, health_issue_id: str, links: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Replace all food links for a health issue."""
        self.client.table("health_issue_foods").delete().eq("health_issue_id", health_issue_id).execute()

        if not links:
            self._invalidate_cache("health_issue_foods")
            return []

        db_links = []
        for link in links:
            db_link = dict(link)
            db_link["health_issue_id"] = health_issue_id
            db_link.pop("id", None)
            db_links.append(db_link)

        if db_links:
            self.client.table("health_issue_foods").insert(db_links).execute()

        self._invalidate_cache("health_issue_foods")
        return self.get_foods_for_health_issue(health_issue_id)

    # ============================================
    # File storage operations (for food images)
    # ============================================

    def upload_file(
        self, bucket: str, path: str, file_data: bytes, content_type: str = "image/jpeg"
    ) -> str | None:
        """Upload a file to Supabase Storage and return the public URL."""
        try:
            # Upload the file
            self.client.storage.from_(bucket).upload(
                path,
                file_data,
                {"content-type": content_type, "upsert": "true"},
            )
            # Get the public URL
            public_url = self.client.storage.from_(bucket).get_public_url(path)
            return public_url
        except Exception as e:
            print(f"Error uploading file: {e}")
            return None

    def delete_file(self, bucket: str, path: str) -> bool:
        """Delete a file from Supabase Storage."""
        try:
            self.client.storage.from_(bucket).remove([path])
            return True
        except Exception as e:
            print(f"Error deleting file: {e}")
            return False

    # ============================================
    # Utility methods
    # ============================================

    def ensure_admin_structure(self) -> None:
        """No-op for Supabase (tables created via migrations)."""
        pass


# Singleton instance
_store_instance: Optional[SupabaseStore] = None


def get_supabase_store() -> SupabaseStore:
    """Get the singleton SupabaseStore instance."""
    global _store_instance
    if _store_instance is None:
        _store_instance = SupabaseStore()
    return _store_instance
