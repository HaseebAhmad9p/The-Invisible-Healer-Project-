#!/usr/bin/env python3
"""
Export current Supabase public data into replayable seed SQL files.

Outputs:
- backend/supabase/seed-data/chunks/*.sql
- backend/supabase/seed-data/seed_full.sql
- backend/supabase/seed-data/seed_reset_then_full.sql
- backend/supabase/seed-data/manifest.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from supabase import Client, create_client

SCRIPT_PATH = Path(__file__).resolve()
BACKEND_DIR = SCRIPT_PATH.parent.parent
DEFAULT_OUTPUT_DIR = BACKEND_DIR / "supabase" / "seed-data"

# Ordered for dependency-safe inserts.
TABLE_ORDER = [
    "categories",
    "symptoms",
    "health_issues",
    "products",
    "remedies",
    "red_flags",
    "disease_symptoms",
    "food_categories",
    "foods",
    "health_issue_foods",
    "food_symptoms",
    "blog_posts",
    "videos",
    "doctors",
    "app_users",
    "auth_identities",
    "chat_sessions",
    "chat_messages",
    "consultation_requests",
    "anonymous_submissions",
    "auth_sessions",
    "auth_audit_log",
    "auth_action_tokens",
    "llm_cache",
]

# These are usually short-lived and environment-specific.
VOLATILE_TABLES = {
    "auth_sessions",
    "auth_action_tokens",
    "llm_cache",
}

ENV_FILES = [
    BACKEND_DIR / ".env",
    BACKEND_DIR / "env.development",
    BACKEND_DIR / "env.production",
    BACKEND_DIR / ".env.local",
]


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _load_env() -> None:
    for env_file in ENV_FILES:
        _load_env_file(env_file)


def _resolve_supabase_credentials() -> tuple[str, str]:
    _load_env()
    url = os.getenv("SUPABASE_URL", "").strip()
    key = (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        or os.getenv("SUPABASE_KEY", "").strip()
    )

    if not url:
        raise RuntimeError(
            "SUPABASE_URL is missing. Set it in backend/.env (or env.development)."
        )
    if not key:
        raise RuntimeError(
            "Service role key missing. Set SUPABASE_SERVICE_ROLE_KEY or SUPABASE_KEY."
        )
    return url, key


def _get_client() -> Client:
    url, key = _resolve_supabase_credentials()
    return create_client(url, key)


def _quote_ident(identifier: str) -> str:
    return f'"{identifier.replace("\"", "\"\"")}"'


def _pick_dollar_tag(payload: str) -> str:
    for i in range(10000):
        tag = f"$seed{i}$"
        if tag not in payload:
            return tag
    raise RuntimeError("Could not find a safe SQL dollar-quote tag.")


def _fetch_all_rows(client: Client, table_name: str, page_size: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    offset = 0
    while True:
        response = (
            client.table(table_name)
            .select("*")
            .order("id")
            .range(offset, offset + page_size - 1)
            .execute()
        )
        batch = response.data or []
        rows.extend(batch)
        if len(batch) < page_size:
            break
        offset += page_size
    return rows


def _normalize_rows(rows: list[dict[str, Any]]) -> tuple[list[str], list[dict[str, Any]]]:
    if not rows:
        return [], []

    columns: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                columns.append(key)

    normalized: list[dict[str, Any]] = []
    for row in rows:
        normalized.append({col: row.get(col) for col in columns})

    normalized.sort(key=lambda item: str(item.get("id", "")))
    return columns, normalized


def _render_table_seed_sql(table_name: str, rows: list[dict[str, Any]]) -> str:
    header = [
        f"-- ============================================",
        f"-- Table: public.{table_name}",
        f"-- Rows: {len(rows)}",
        f"-- ============================================",
    ]

    if not rows:
        return "\n".join(header + [f"-- No rows in public.{table_name}", ""])

    columns, normalized_rows = _normalize_rows(rows)
    if not columns:
        return "\n".join(header + [f"-- No columns detected for public.{table_name}", ""])

    if "id" not in columns:
        raise RuntimeError(
            f"Table '{table_name}' does not contain 'id'; exporter currently requires it."
        )

    payload = json.dumps(normalized_rows, ensure_ascii=False, separators=(",", ":"))
    tag = _pick_dollar_tag(payload)

    quoted_table = _quote_ident(table_name)
    quoted_columns = [_quote_ident(col) for col in columns]
    column_list = ", ".join(quoted_columns)
    update_columns = [col for col in columns if col != "id"]
    update_assignments = ",\n    ".join(
        f"{_quote_ident(col)} = EXCLUDED.{_quote_ident(col)}" for col in update_columns
    )

    statement = f"""INSERT INTO public.{quoted_table} ({column_list})
SELECT {column_list}
FROM jsonb_populate_recordset(NULL::public.{quoted_table}, {tag}{payload}{tag}::jsonb)
ON CONFLICT ("id") DO UPDATE SET
    {update_assignments};
"""
    return "\n".join(header + [statement, ""])


def _build_reset_sql(table_names: list[str]) -> str:
    quoted = ", ".join(f'public.{_quote_ident(table)}' for table in table_names)
    return f"""-- Auto-generated reset script.
-- WARNING: This removes existing rows from all seeded public tables.
BEGIN;
TRUNCATE TABLE {quoted} RESTART IDENTITY CASCADE;
COMMIT;
"""


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def export_seed_data(
    output_dir: Path,
    page_size: int,
    include_volatile: bool,
) -> dict[str, Any]:
    client = _get_client()

    tables = list(TABLE_ORDER)
    if not include_volatile:
        tables = [table for table in tables if table not in VOLATILE_TABLES]

    chunks_dir = output_dir / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)

    generated_at = datetime.now(timezone.utc).isoformat()
    manifest_tables: list[dict[str, Any]] = []
    full_sql_parts: list[str] = [
        "-- Auto-generated by backend/scripts/export_supabase_seed_sql.py",
        f"-- Generated at: {generated_at}",
        "",
        "BEGIN;",
        "",
    ]

    for index, table_name in enumerate(tables, start=1):
        rows = _fetch_all_rows(client, table_name, page_size=page_size)
        chunk_sql = _render_table_seed_sql(table_name, rows)
        chunk_filename = f"{index:03d}_{table_name}.sql"
        chunk_path = chunks_dir / chunk_filename
        _write_text(chunk_path, chunk_sql)

        full_sql_parts.append(chunk_sql)
        manifest_tables.append(
            {
                "table": table_name,
                "rows": len(rows),
                "chunk_file": f"chunks/{chunk_filename}",
            }
        )
        print(f"[seed-export] {table_name:<24} rows={len(rows)}")

    full_sql_parts.append("COMMIT;\n")

    seed_full_path = output_dir / "seed_full.sql"
    _write_text(seed_full_path, "\n".join(full_sql_parts))

    # Reset + reseed convenience file.
    reset_then_full_parts = [
        _build_reset_sql(tables).rstrip(),
        "",
        "-- Re-seed data",
        (output_dir / "seed_full.sql").read_text(encoding="utf-8"),
    ]
    _write_text(output_dir / "seed_reset_then_full.sql", "\n".join(reset_then_full_parts))

    manifest = {
        "generated_at": generated_at,
        "tables": manifest_tables,
        "total_tables": len(manifest_tables),
        "total_rows": sum(item["rows"] for item in manifest_tables),
        "include_volatile": include_volatile,
    }
    _write_text(output_dir / "manifest.json", json.dumps(manifest, indent=2))

    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export current Supabase rows into reusable seed SQL files."
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help=f"Output directory (default: {DEFAULT_OUTPUT_DIR})",
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=1000,
        help="Pagination size for table reads (default: 1000).",
    )
    parser.add_argument(
        "--exclude-volatile",
        action="store_true",
        help="Exclude volatile tables: auth_sessions, auth_action_tokens, llm_cache.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output_dir).resolve()

    try:
        manifest = export_seed_data(
            output_dir=output_dir,
            page_size=args.page_size,
            include_volatile=not args.exclude_volatile,
        )
    except Exception as exc:  # pragma: no cover - operational script
        print(f"[seed-export] ERROR: {exc}")
        return 1

    print(
        f"[seed-export] Done. tables={manifest['total_tables']} rows={manifest['total_rows']} "
        f"path={output_dir}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
