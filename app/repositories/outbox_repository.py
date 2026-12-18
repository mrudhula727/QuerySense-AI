"""Repository for NotificationOutbox and EmailLogs (SRS FR-5.5, FR-5.6, DR-4)."""

from typing import Any
from app.repositories.base_repository import BaseRepository


class OutboxRepository(BaseRepository):
    """Data access layer for idempotent email notification outbox events."""

    def enqueue_event(
        self,
        event_key: str,
        company_id: int,
        ticket_id: int | None,
        event_type: str,
        recipient_email: str,
        recipient_type: str,
        payload_json: str,
    ) -> int:
        """Insert a notification outbox row, ignoring duplicate event_key values."""
        sql = (
            "INSERT IGNORE INTO NotificationOutbox "
            "(event_key, company_id, ticket_id, event_type, recipient_email, recipient_type, payload_json, status) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, 'pending')"
        )
        return self.execute(
            sql,
            (event_key, company_id, ticket_id, event_type, recipient_email, recipient_type, payload_json),
        )

    def fetch_pending(self, limit: int = 20) -> list[dict[str, Any]]:
        """Fetch pending outbox events ready for delivery."""
        sql = (
            "SELECT * FROM NotificationOutbox WHERE status = 'pending' "
            "ORDER BY created_at ASC LIMIT %s"
        )
        return self.fetch_all(sql, (limit,))
