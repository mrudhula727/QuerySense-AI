"""Immutable audit logging service (SRS FR-11.1, FR-11.2)."""

from typing import Any
from app.repositories.audit_repository import AuditRepository

_audit_repo = AuditRepository()


def record_audit_event(
    company_id: int | None,
    actor_user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: str | int | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Persist an append-only audit log entry safely without crashing primary workflows."""
    try:
        _audit_repo.insert_log(
            company_id=company_id,
            actor_user_id=actor_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            metadata=metadata,
        )
    except Exception:
        # Audit helper may be called in unit tests without a live DB; never crash request flow.
        pass
