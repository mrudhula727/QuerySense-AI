"""Shared application extensions and PostgreSQL (Neon DB) connection helper."""

from contextlib import contextmanager
from typing import Any, Iterator
from flask import current_app
import psycopg
from psycopg.rows import dict_row


def build_pg_conninfo(cfg: dict[str, Any]) -> str:
    """Build a PostgreSQL connection string from DATABASE_URL or discrete DB_* settings."""
    database_url = (cfg.get("DATABASE_URL") or "").strip()
    if database_url:
        if "sslmode=" not in database_url and "neon.tech" in database_url:
            sep = "&" if "?" in database_url else "?"
            return f"{database_url}{sep}sslmode=require"
        return database_url

    host = cfg["DB_HOST"]
    port = int(cfg["DB_PORT"])
    dbname = cfg["DB_NAME"]
    user = cfg["DB_USER"]
    password = cfg["DB_PASSWORD"]
    sslmode = cfg.get("DB_SSLMODE", "require")
    return f"host={host} port={port} dbname={dbname} user={user} password={password} sslmode={sslmode}"


def get_db_connection(config: dict[str, Any] | None = None) -> psycopg.Connection[dict[str, Any]]:
    """Create a PostgreSQL connection using app config or explicit config dict."""
    cfg = config or current_app.config
    conninfo = build_pg_conninfo(cfg)
    return psycopg.connect(conninfo, row_factory=dict_row, autocommit=False)


@contextmanager
def db_cursor(commit: bool = False) -> Iterator[psycopg.Cursor[dict[str, Any]]]:
    """Provide a transactional PostgreSQL cursor with automatic cleanup."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
