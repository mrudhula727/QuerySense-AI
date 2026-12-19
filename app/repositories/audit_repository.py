"""Append-only repository for AuditLogs (SRS FR-11.1, FR-11.2)."""

import json
from typing import Any
from app.repositories.base_repository import BaseRepository


class AuditRepository(BaseRepository):
    """Persist and inspect immutable audit logs."""

    def insert_log(
        self,
        company_id: int | None,
        actor_user_id: int | None,
        action: str,
        entity_type: str,
        entity_id: str | int | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        sql = (
            "INSERT INTO AuditLogs (company_id, actor_user_id, action, entity_type, entity_id, metadata_json) "
            "VALUES (%s, %s, %s, %s, %s, %s::jsonb)"
        )
        self.execute(
            sql,
            (
                company_id,
                actor_user_id,
                action,
                entity_type,
                str(entity_id) if entity_id is not None else None,
                json.dumps(metadata) if metadata is not None else None,
            ),
        )

    def list_logs(self, company_id: int, limit: int = 100) -> list[dict[str, Any]]:
        sql = (
            "SELECT a.id, a.company_id, a.actor_user_id, u.full_name AS actor_name, u.role AS actor_role, "
            "a.action, a.entity_type, a.entity_id, a.metadata_json, a.created_at "
            "FROM AuditLogs a LEFT JOIN Users u ON u.id = a.actor_user_id "
            "WHERE a.company_id = %s ORDER BY a.created_at DESC LIMIT %s"
        )
        return self.fetch_all(sql, (company_id, limit))
