"""Email notification logs, worker triggers, and audit log routes (SRS FR-5.6, FR-6.2, FR-11.1)."""

from flask import Blueprint, current_app
from app.repositories.audit_repository import AuditRepository
from app.repositories.outbox_repository import OutboxRepository
from app.routes.helpers import ok
from app.security.rbac import ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER, roles_required
from app.security.tenant import get_current_company_id
from workers.email_worker import process_pending_outbox_events
from workers.sla_worker import check_overdue_tickets

notifications_bp = Blueprint("notifications", __name__)
_outbox_repo = OutboxRepository()
_audit_repo = AuditRepository()


@notifications_bp.get("/logs")
@roles_required(ROLE_COMPANY_ADMIN)
def list_notification_logs():
    """Inspect notification outbox and email delivery attempt history."""
    return ok(_outbox_repo.list_outbox_and_logs(get_current_company_id()))


@notifications_bp.post("/process-outbox")
@roles_required(ROLE_COMPANY_ADMIN)
def trigger_outbox_batch():
    """Process pending NotificationOutbox items immediately (useful for demos alongside email_worker.py)."""
    processed = process_pending_outbox_events(max_retries=current_app.config["EMAIL_MAX_RETRIES"])
    return ok({"processed": processed})


@notifications_bp.post("/run-sla-check")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER)
def trigger_sla_check():
    """Run an overdue SLA check pass immediately (useful for demos alongside sla_worker.py)."""
    escalated = check_overdue_tickets()
    return ok({"escalated": escalated})


@notifications_bp.get("/audit-logs")
@roles_required(ROLE_COMPANY_ADMIN)
def list_audit_logs():
    """Inspect immutable administrative and operational audit logs."""
    return ok(_audit_repo.list_logs(get_current_company_id()))
