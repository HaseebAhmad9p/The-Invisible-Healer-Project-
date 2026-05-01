#!/usr/bin/env python3
"""
Migration script to move JSON data to Supabase PostgreSQL.

Run this script once to migrate existing data from JSON files to Supabase.

Usage:
    python scripts/migrate_to_supabase.py
"""
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

# Add backend to path
backend_dir = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from supabase import create_client, Client


# Supabase credentials - load from environment
import os

# Load .env file manually
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("ERROR: SUPABASE_URL and SUPABASE_KEY must be set in backend/.env")
    sys.exit(1)

# Data directory
DATA_DIR = Path(__file__).parent.parent / "data"


def get_client() -> Client:
    """Get Supabase client."""
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def load_json_files(directory: Path) -> list[dict]:
    """Load all JSON files from a directory."""
    if not directory.exists():
        return []

    entities = []
    for file_path in sorted(directory.glob("*.json")):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                entities.append(data)
        except Exception as e:
            print(f"  Warning: Failed to load {file_path.name}: {e}")
    return entities


def transform_for_db(entity: dict, entity_type: str) -> dict:
    """Transform entity from JSON format to database format."""
    db_data = dict(entity)

    # Handle metadata
    if "metadata" in db_data:
        metadata = db_data.pop("metadata")
        db_data["version"] = metadata.get("version", 1)

    # Remove created_at/updated_at if present (will be auto-generated)
    db_data.pop("created_at", None)
    db_data.pop("updated_at", None)

    return db_data


def migrate_categories(client: Client) -> int:
    """Migrate categories to Supabase."""
    print("\n📁 Migrating categories...")
    categories_dir = DATA_DIR / "categories"
    entities = load_json_files(categories_dir)

    if not entities:
        print("  No categories found")
        return 0

    count = 0
    for entity in entities:
        try:
            db_data = transform_for_db(entity, "categories")
            client.table("categories").upsert(db_data).execute()
            print(f"  ✓ {db_data['id']}")
            count += 1
        except Exception as e:
            print(f"  ✗ {entity.get('id', 'unknown')}: {e}")

    return count


def migrate_questions(client: Client) -> int:
    """Migrate questions to Supabase."""
    print("\n❓ Migrating questions...")
    questions_dir = DATA_DIR / "questions"
    entities = load_json_files(questions_dir)

    if not entities:
        print("  No questions found")
        return 0

    count = 0
    for entity in entities:
        try:
            db_data = transform_for_db(entity, "questions")
            # Ensure choices is an array
            if "choices" not in db_data or db_data["choices"] is None:
                db_data["choices"] = []
            client.table("questions").upsert(db_data).execute()
            print(f"  ✓ {db_data['id']}")
            count += 1
        except Exception as e:
            print(f"  ✗ {entity.get('id', 'unknown')}: {e}")

    return count


def migrate_symptoms(client: Client) -> int:
    """Migrate symptoms to Supabase."""
    print("\n🩺 Migrating symptoms...")
    symptoms_dir = DATA_DIR / "symptoms"
    entities = load_json_files(symptoms_dir)

    if not entities:
        print("  No symptoms found")
        return 0

    count = 0
    for entity in entities:
        try:
            db_data = transform_for_db(entity, "symptoms")
            # Ensure arrays
            db_data.setdefault("patient_phrases", [])
            db_data.setdefault("synonyms", [])
            db_data.setdefault("questions", [])
            db_data.setdefault("linked_products", [])
            db_data.setdefault("linked_remedies", [])
            client.table("symptoms").upsert(db_data).execute()
            print(f"  ✓ {db_data['id']}")
            count += 1
        except Exception as e:
            print(f"  ✗ {entity.get('id', 'unknown')}: {e}")

    return count


def migrate_health_issues(client: Client) -> int:
    """Migrate health issues to Supabase."""
    print("\n🏥 Migrating health issues...")
    health_issues_dir = DATA_DIR / "health_issues"
    entities = load_json_files(health_issues_dir)

    if not entities:
        print("  No health issues found")
        return 0

    count = 0
    for entity in entities:
        try:
            db_data = transform_for_db(entity, "health_issues")
            # Ensure arrays
            db_data.setdefault("aliases", [])
            db_data.setdefault("red_flag_ids", [])
            db_data.setdefault("baseline_product_ids", [])
            db_data.setdefault("baseline_remedy_ids", [])
            # Remove related_symptoms (stored in separate table)
            db_data.pop("related_symptoms", None)
            client.table("health_issues").upsert(db_data).execute()
            print(f"  ✓ {db_data['id']}")
            count += 1
        except Exception as e:
            print(f"  ✗ {entity.get('id', 'unknown')}: {e}")

    return count


def migrate_products(client: Client) -> int:
    """Migrate products to Supabase."""
    print("\n💊 Migrating products...")
    products_dir = DATA_DIR / "products"
    entities = load_json_files(products_dir)

    if not entities:
        print("  No products found")
        return 0

    count = 0
    for entity in entities:
        try:
            db_data = transform_for_db(entity, "products")
            db_data.setdefault("formulation", [])
            db_data.setdefault("warnings", [])
            db_data.setdefault("flags", {"educational_only": False, "rx_reference": False})
            client.table("products").upsert(db_data).execute()
            print(f"  ✓ {db_data['id']}")
            count += 1
        except Exception as e:
            print(f"  ✗ {entity.get('id', 'unknown')}: {e}")

    return count


def migrate_remedies(client: Client) -> int:
    """Migrate remedies to Supabase."""
    print("\n🌿 Migrating remedies...")
    remedies_dir = DATA_DIR / "remedies"
    entities = load_json_files(remedies_dir)

    if not entities:
        print("  No remedies found")
        return 0

    count = 0
    for entity in entities:
        try:
            db_data = transform_for_db(entity, "remedies")
            db_data.setdefault("warnings", [])
            client.table("remedies").upsert(db_data).execute()
            print(f"  ✓ {db_data['id']}")
            count += 1
        except Exception as e:
            print(f"  ✗ {entity.get('id', 'unknown')}: {e}")

    return count


def migrate_red_flags(client: Client) -> int:
    """Migrate red flags to Supabase."""
    print("\n🚩 Migrating red flags...")
    red_flags_dir = DATA_DIR / "red_flags"
    entities = load_json_files(red_flags_dir)

    if not entities:
        print("  No red flags found")
        return 0

    count = 0
    for entity in entities:
        try:
            db_data = transform_for_db(entity, "red_flags")
            db_data.setdefault("triggers", [])
            db_data.setdefault("linked_symptoms", [])
            client.table("red_flags").upsert(db_data).execute()
            print(f"  ✓ {db_data['id']}")
            count += 1
        except Exception as e:
            print(f"  ✗ {entity.get('id', 'unknown')}: {e}")

    return count


def migrate_disease_symptoms_links(client: Client) -> int:
    """Migrate disease-symptoms links to Supabase."""
    print("\n🔗 Migrating disease-symptoms links...")
    links_file = DATA_DIR / "links" / "disease_symptoms.json"

    if not links_file.exists():
        print("  No disease_symptoms.json found")
        return 0

    try:
        with open(links_file, "r", encoding="utf-8") as f:
            links = json.load(f)
    except Exception as e:
        print(f"  Failed to load links file: {e}")
        return 0

    if not links:
        print("  No links found")
        return 0

    count = 0
    for link in links:
        try:
            db_link = {
                "disease_id": link["disease_id"],
                "symptom_id": link["symptom_id"],
                "weight": link.get("weight", 0.5),
                "is_hallmark": link.get("is_hallmark", False),
                "typical": link.get("typical", "common"),
            }
            client.table("disease_symptoms").upsert(
                db_link,
                on_conflict="disease_id,symptom_id"
            ).execute()
            print(f"  ✓ {db_link['disease_id']} -> {db_link['symptom_id']}")
            count += 1
        except Exception as e:
            print(f"  ✗ {link}: {e}")

    return count


def main():
    """Run the migration."""
    print("=" * 60)
    print("🚀 The Invisible Healer - JSON to Supabase Migration")
    print("=" * 60)
    print(f"\nData directory: {DATA_DIR}")
    print(f"Supabase URL: {SUPABASE_URL}")

    # Connect to Supabase
    print("\n📡 Connecting to Supabase...")
    try:
        client = get_client()
        # Test connection
        client.table("categories").select("id").limit(1).execute()
        print("  ✓ Connected successfully")
    except Exception as e:
        print(f"  ✗ Connection failed: {e}")
        print("\n⚠️  Make sure you've run the schema.sql in Supabase first!")
        sys.exit(1)

    # Run migrations
    totals = {}
    totals["categories"] = migrate_categories(client)
    totals["questions"] = migrate_questions(client)
    totals["symptoms"] = migrate_symptoms(client)
    totals["health_issues"] = migrate_health_issues(client)
    totals["products"] = migrate_products(client)
    totals["remedies"] = migrate_remedies(client)
    totals["red_flags"] = migrate_red_flags(client)
    totals["disease_symptoms"] = migrate_disease_symptoms_links(client)

    # Summary
    print("\n" + "=" * 60)
    print("📊 Migration Summary")
    print("=" * 60)
    total = 0
    for entity_type, count in totals.items():
        print(f"  {entity_type}: {count} records")
        total += count
    print(f"\n  Total: {total} records migrated")
    print("=" * 60)
    print("✅ Migration complete!")


if __name__ == "__main__":
    main()
