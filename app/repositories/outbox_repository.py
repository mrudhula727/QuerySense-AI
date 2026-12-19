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
    ) -> int | None:
        """Insert a notification outbox row, ignoring duplicate event_key values."""
        sql = (
            "INSERT INTO NotificationOutbox "
            "(event_key, company_id, ticket_id, event_type, recipient_email, recipient_type, payload_json, status) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, 'pending') "
            "ON CONFLICT (event_key) DO NOTHING "
            "RETURNING id"
        )
        row = self.insert_returning(
            sql,
            (event_key, company_id, ticket_id, event_type, recipient_email, recipient_type, payload_json),
        )
        return int(row["id"]) if row else None

    def fetch_pending(self, limit: int = 20) -> list[dict[str, Any]]:
        """Fetch pending outbox events ready for delivery."""
        sql = (
            "SELECT * FROM NotificationOutbox WHERE status = 'pending' "
            "ORDER BY created_at ASC LIMIT %s"
        )
        return self.fetch_all(sql, (limit,))

    def mark_sent(self, outbox_id: int) -> None:
        self.execute(
            "UPDATE NotificationOutbox SET status = 'sent', last_error = NULL WHERE id = %s",
            (outbox_id,),
        )

    def mark_retry_or_failed(self, outbox_id: int, next_retry_count: int, max_retries: int, error_msg: str) -> None:
        new_status = "failed" if next_retry_count >= max_retries else "pending"
        self.execute(
            "UPDATE NotificationOutbox SET status = %s, retry_count = %s, last_error = %s WHERE id = %s",
            (new_status, next_retry_count, error_msg[:1000], outbox_id),
        )

    def log_attempt(
        self,
        outbox_id: int,
        company_id: int,
        attempt_number: int,
        delivery_status: str,
        error_message: str | None = None,
    ) -> None:
        self.execute(
            "INSERT INTO EmailLogs (outbox_id, company_id, attempt_number, delivery_status, error_message) "
            "VALUES (%s, %s, %s, %s, %s)",
            (outbox_id, company_id, attempt_number, delivery_status, error_message),
        )

    def list_outbox_and_logs(self, company_id: int, limit: int = 50) -> list[dict[str, Any]]:
        sql = (
            "SELECT o.id, o.event_key, o.ticket_id, o.event_type, o.recipient_email, o.recipient_type, "
            "o.status, o.retry_count, o.last_error, o.created_at, o.updated_at, "
            "COALESCE((SELECT COUNT(*) FROM EmailLogs el WHERE el.outbox_id = o.id), 0) AS attempt_count "
            "FROM NotificationOutbox o WHERE o.company_id = %s ORDER BY o.created_at DESC LIMIT %s"
        )
        return self.fetch_all(sql, (company_id, limit))
