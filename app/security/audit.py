"""Immutable audit logging service (SRS FR-11.1, FR-11.2)."""

from typing import Any


def record_audit_event(
    company_id: int | None,
    actor_user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: str | int | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Record an administrative or operational audit log entry.

    Implementation will persist append-only records into the AuditLogs table.
    """
    _ = (company_id, actor_user_id, action, entity_type, entity_id, metadata)
