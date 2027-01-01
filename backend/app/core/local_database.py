"""SQLite implementation of the small query interface used by this application.

Rows retain the existing logical schema (including JSON arrays/documents). This is
not a PostgreSQL emulator: unsupported operations fail rather than silently pass.
Authentication and entity validation continue to live in the existing services.
"""
from __future__ import annotations

from datetime import datetime, timezone
from contextlib import contextmanager
import json
import math
from pathlib import Path
import re
import sqlite3
from types import SimpleNamespace
from uuid import uuid4

TABLES = frozenset({
    "categories", "symptoms", "health_issues", "products", "remedies", "red_flags",
    "disease_symptoms", "food_categories", "foods", "health_issue_foods", "food_symptoms",
    "blog_posts", "videos", "doctors", "consultation_requests", "anonymous_submissions",
    "app_users", "auth_identities", "auth_sessions", "auth_action_tokens", "auth_audit_log",
    "chat_sessions", "chat_messages", "llm_cache", "app_runtime_config", "rag_chunks", "rag_query_logs",
})
UNIQUE_FIELDS = {
    "app_users": [("email",)],
    "auth_identities": [("provider", "provider_user_id"), ("provider", "user_id")],
    "auth_sessions": [("session_token_hash",)],
    "auth_action_tokens": [("token_hash",)],
    "chat_sessions": [("session_id",)],
    "llm_cache": [("cache_key",)],
    "app_runtime_config": [("key",)],
    "rag_chunks": [("source_path",)],
    "disease_symptoms": [("disease_id", "symptom_id")],
    "health_issue_foods": [("health_issue_id", "food_id")],
    "food_symptoms": [("food_id", "symptom_id")],
    "blog_posts": [("slug",)],
    "videos": [("slug",)],
    "consultation_requests": [("public_request_id",)],
}


def _identifier(value: str) -> str:
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", value):
        raise ValueError("Invalid database identifier")
    return value


def _field(value: str) -> str:
    return f"json_extract(row, '$.{_identifier(value)}')"


class LocalClient:
    def __init__(self, path: str | Path):
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            for table in sorted(TABLES):
                db.execute(f'CREATE TABLE IF NOT EXISTS "{table}" (id TEXT PRIMARY KEY, row TEXT NOT NULL CHECK(json_valid(row)))')
                for index, fields in enumerate(UNIQUE_FIELDS.get(table, [])):
                    expressions = ",".join(_field(field) for field in fields)
                    db.execute(f'CREATE UNIQUE INDEX IF NOT EXISTS "uq_{table}_{index}" ON "{table}" ({expressions})')
        self.path.chmod(0o600)

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def table(self, name: str):
        if name not in TABLES:
            raise ValueError(f"Unknown local table: {name}")
        return LocalQuery(self, name)

    def rpc(self, name: str, params: dict):
        if name != "search_rag_chunks":
            raise NotImplementedError(f"Unsupported local RPC: {name}")
        return SimpleNamespace(execute=lambda: self.search_chunks(params))

    def search_chunks(self, params: dict):
        query = self.table("rag_chunks").select("*")
        for field, value in (params.get("filter") or {"visibility": "public"}).items():
            query.eq(field, value)
        tokens = set(re.findall(r"\w+", params.get("query_text", "").lower()))
        vector = params.get("query_embedding") or []
        norm = math.sqrt(sum(x*x for x in vector))
        hits = []
        for row in query.execute().data:
            stored = row.get("embedding") or []
            denominator = norm * math.sqrt(sum(x*x for x in stored)) if len(stored) == len(vector) else 0
            similarity = sum(a*b for a,b in zip(vector, stored)) / denominator if denominator else 0
            words = set(re.findall(r"\w+", (row.get("title", "") + " " + row.get("content", "")).lower()))
            text_rank = len(tokens & words) / max(1, len(tokens))
            if similarity < params.get("match_threshold", .55) and not text_rank:
                continue
            hits.append(dict(row, similarity=similarity if similarity >= params.get("match_threshold", .55) else None, text_rank=text_rank))
        # Reciprocal rank fusion, matching the existing vector + lexical design.
        vector_rank = {r["id"]: i for i,r in enumerate(sorted([r for r in hits if r["similarity"] is not None], key=lambda r:r["similarity"], reverse=True)[:50], 1)}
        text_rank = {r["id"]: i for i,r in enumerate(sorted([r for r in hits if r["text_rank"]], key=lambda r:r["text_rank"], reverse=True)[:50], 1)}
        for row in hits:
            row["rrf_score"] = (1/(60+vector_rank[row["id"]]) if row["id"] in vector_rank else 0) + (1/(60+text_rank[row["id"]]) if row["id"] in text_rank else 0)
        return SimpleNamespace(data=sorted([r for r in hits if r["rrf_score"]], key=lambda r:r["rrf_score"], reverse=True)[:max(1,min(50,int(params.get("match_count", 8))))], count=None)


class LocalQuery:
    def __init__(self, client: LocalClient, table: str):
        self.client, self.name = client, table
        self.operation, self.payload = "select", None
        self.columns, self.count_mode, self.head = "*", None, False
        self.conditions, self.values, self.orders = [], [], []
        self.take, self.offset, self.conflict = None, 0, "id"

    def select(self, columns="*", count=None, head=False):
        self.columns, self.count_mode, self.head = columns, count, head
        if columns != "*":
            for field in columns.split(","):
                _identifier(field.strip())
        return self

    def insert(self, payload):
        self.operation, self.payload = "insert", payload
        return self

    def upsert(self, payload, on_conflict="id"):
        self.operation, self.payload, self.conflict = "upsert", payload, on_conflict
        for field in on_conflict.split(","):
            _identifier(field.strip())
        return self

    def update(self, payload):
        self.operation, self.payload = "update", payload
        return self

    def delete(self):
        self.operation = "delete"
        return self

    def _compare(self, field, operator, value):
        self.conditions.append(f"{_field(field)} {operator} ?")
        self.values.append(value)
        return self

    def eq(self, field, value): return self._compare(field, "=", value)
    def neq(self, field, value): return self._compare(field, "!=", value)
    def gte(self, field, value): return self._compare(field, ">=", value)
    def lte(self, field, value): return self._compare(field, "<=", value)

    def is_(self, field, value):
        if value not in {"null", None}:
            raise NotImplementedError("Only IS NULL is used by local queries")
        self.conditions.append(f"{_field(field)} IS NULL")
        return self

    def in_(self, field, values):
        values = list(values)
        self.conditions.append(f"{_field(field)} IN ({','.join('?' for _ in values)})" if values else "0")
        self.values.extend(values)
        return self

    def order(self, field, desc=False):
        self.orders.append(f"{_field(field)} {'DESC' if desc else 'ASC'}")
        return self

    def limit(self, value):
        self.take = max(0, int(value))
        return self

    def range(self, start, end):
        self.offset, self.take = max(0, int(start)), max(0, int(end)-int(start)+1)
        return self

    def _rows(self, db):
        where = " WHERE " + " AND ".join(self.conditions) if self.conditions else ""
        count = db.execute(f'SELECT count(*) FROM "{self.name}"{where}', self.values).fetchone()[0]
        sql = f'SELECT id,row FROM "{self.name}"{where}'
        if self.orders: sql += " ORDER BY " + ",".join(self.orders)
        parameters = list(self.values)
        if self.take is not None:
            sql += " LIMIT ? OFFSET ?"
            parameters += [self.take, self.offset]
        return db.execute(sql, parameters).fetchall(), count

    def execute(self):
        now = datetime.now(timezone.utc).isoformat()
        try:
            with self.client.connect() as db:
                # Serialize read-modify-write operations across worker threads.
                if self.operation != "select": db.execute("BEGIN IMMEDIATE")
                output = []
                if self.operation in {"insert", "upsert"}:
                    payloads = self.payload if isinstance(self.payload, list) else [self.payload]
                    for payload in payloads:
                        row = dict(payload)
                        old = None
                        if self.operation == "upsert":
                            keys = [key.strip() for key in self.conflict.split(",")]
                            if any(key not in row for key in keys): raise ValueError("Upsert conflict key missing")
                            condition = " AND ".join(f"{_field(key)} = ?" for key in keys)
                            old = db.execute(f'SELECT id,row FROM "{self.name}" WHERE {condition}', [row[key] for key in keys]).fetchone()
                        if old:
                            row = {**json.loads(old["row"]), **row, "id": old["id"], "updated_at": now}
                            db.execute(f'UPDATE "{self.name}" SET row=? WHERE id=?', [json.dumps(row), old["id"]])
                        else:
                            row.setdefault("id", str(uuid4()))
                            row.setdefault("created_at", now)
                            if self.name not in {"disease_symptoms", "food_symptoms", "health_issue_foods"}:
                                row.setdefault("updated_at", now)
                            if self.name == "app_users": row.setdefault("status", "active")
                            if self.name == "chat_sessions": row.setdefault("session_id", row["id"])
                            db.execute(f'INSERT INTO "{self.name}" (id,row) VALUES (?,?)', [row["id"], json.dumps(row)])
                        output.append(row)
                    count = len(output)
                else:
                    records, count = self._rows(db)
                    for record in records:
                        row = json.loads(record["row"])
                        if self.operation == "update":
                            if "id" in self.payload and self.payload["id"] != row["id"]: raise ValueError("Cannot change row id")
                            row.update(self.payload)
                            if self.name not in {"disease_symptoms", "food_symptoms", "health_issue_foods"}:
                                row["updated_at"] = now
                            db.execute(f'UPDATE "{self.name}" SET row=? WHERE id=?', [json.dumps(row), record["id"]])
                        elif self.operation == "delete":
                            db.execute(f'DELETE FROM "{self.name}" WHERE id=?', [record["id"]])
                        output.append(row)
                if self.columns != "*":
                    output = [{field.strip():row.get(field.strip()) for field in self.columns.split(",")} for row in output]
                return SimpleNamespace(data=[] if self.head else output, count=count if self.count_mode else None)
        except sqlite3.IntegrityError as exc:
            # Match the duplicate error handled by the existing auth service.
            from postgrest.exceptions import APIError
            raise APIError({"code":"23505", "message":"Local database constraint violation", "details":None, "hint":None}) from exc
