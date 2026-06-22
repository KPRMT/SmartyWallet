"""Apply db/init.sql to a database.

In Docker, Postgres runs init.sql automatically on first boot. For local dev and
tests we apply the same file here so there is a single source of truth for the
schema (the ORM models intentionally do NOT own DDL — they map to it).
"""
from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy.engine import Engine

# backend/app/core/schema.py -> repo root is three parents up from this file's dir
_DEFAULT_SQL = Path(__file__).resolve().parents[3] / "db" / "init.sql"


def schema_sql_path() -> Path:
    return Path(os.environ.get("SCHEMA_SQL_PATH", str(_DEFAULT_SQL)))


def apply_schema(engine: Engine, sql_path: Path | None = None) -> None:
    """Execute the full schema script (idempotent — safe to re-run)."""
    path = sql_path or schema_sql_path()
    sql = path.read_text(encoding="utf-8")
    raw = engine.raw_connection()
    try:
        # Set autocommit on the *actual* psycopg3 driver connection — the DDL must
        # commit per-statement, otherwise it is rolled back when the pooled
        # connection is returned. psycopg3 runs multi-statement scripts in one
        # execute() as long as no parameters are passed.
        dbapi_conn = raw.driver_connection
        prev_autocommit = dbapi_conn.autocommit
        dbapi_conn.autocommit = True
        try:
            with dbapi_conn.cursor() as cur:
                cur.execute(sql)
        finally:
            dbapi_conn.autocommit = prev_autocommit
    finally:
        raw.close()
