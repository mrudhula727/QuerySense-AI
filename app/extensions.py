"""Shared application extensions and MySQL connection helper."""

from contextlib import contextmanager
from typing import Iterator
import pymysql
from pymysql.cursors import DictCursor
from flask import current_app


def get_db_connection(config: dict | None = None) -> pymysql.connections.Connection:
    """Create a MySQL connection using app config or explicit config dict."""
    cfg = config or current_app.config
    return pymysql.connect(
        host=cfg["DB_HOST"],
        port=int(cfg["DB_PORT"]),
        user=cfg["DB_USER"],
        password=cfg["DB_PASSWORD"],
        database=cfg["DB_NAME"],
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
    )


@contextmanager
def db_cursor(commit: bool = False) -> Iterator[DictCursor]:
    """Provide a transactional MySQL cursor with automatic cleanup."""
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
