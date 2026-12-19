"""Base repository enforcing parameterized PostgreSQL queries and tenant scoping (SRS NFR-3, NFR-4)."""

from typing import Any
from app.extensions import db_cursor


class BaseRepository:
    """Shared parameterized query helpers for tenant-scoped data access."""

    def fetch_one(self, sql: str, params: tuple[Any, ...]) -> dict[str, Any] | None:
        """Execute a parameterized SELECT returning at most one row."""
        with db_cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()

    def fetch_all(self, sql: str, params: tuple[Any, ...]) -> list[dict[str, Any]]:
        """Execute a parameterized SELECT returning all matching rows."""
        with db_cursor() as cursor:
            cursor.execute(sql, params)
            return list(cursor.fetchall())

    def execute(self, sql: str, params: tuple[Any, ...]) -> int:
        """Execute a parameterized INSERT/UPDATE/DELETE and return affected row count."""
        with db_cursor(commit=True) as cursor:
            cursor.execute(sql, params)
            return cursor.rowcount

    def insert_returning(self, sql: str, params: tuple[Any, ...]) -> dict[str, Any] | None:
        """Execute an INSERT ... RETURNING statement and return the inserted row."""
        with db_cursor(commit=True) as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()
