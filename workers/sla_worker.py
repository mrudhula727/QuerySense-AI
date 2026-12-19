"""Background worker monitoring ticket SLAs and triggering escalations (SRS FR-6.2 to FR-6.4)."""

from datetime import datetime, timezone
import time
from app.config import Config
from app.models.enums import TICKET_STATUS_ESCALATED
from app.repositories.ticket_repository import TicketRepository
from app.repositories.user_repository import UserRepository
from app.services.email_service import build_event_key, enqueue_notification_safe

_ticket_repo = TicketRepository()
_user_repo = UserRepository()


def check_overdue_tickets() -> int:
    """Evaluate active ticket SLA deadlines, record escalations, and enqueue notifications."""
    overdue_tickets = _ticket_repo.find_overdue_active_tickets()
    escalated_count = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    for ticket in overdue_tickets:
        company_id = ticket["company_id"]
        ticket_id = ticket["id"]
        reason = "Automatic SLA breach escalation"

        _ticket_repo.update_ticket_fields(company_id, ticket_id, {"status": TICKET_STATUS_ESCALATED})
        _ticket_repo.add_history(company_id, ticket_id, None, "status", ticket["status"], TICKET_STATUS_ESCALATED)
        _ticket_repo.add_escalation(company_id, ticket_id, reason)

        recipients = set(_user_repo.get_department_notification_recipients(company_id, ticket.get("department_id")))
        if ticket.get("assigned_agent_email"):
            recipients.add(ticket["assigned_agent_email"])

        for email in recipients:
            enqueue_notification_safe(
                event_key=build_event_key("ticket_overdue", ticket_id, "internal", email),
                company_id=company_id,
                ticket_id=ticket_id,
                event_type="ticket_overdue",
                recipient_email=email,
                recipient_type="internal",
                payload={
                    "ticket_code": ticket["ticket_code"],
                    "issue_summary": ticket["subject"],
                    "message": reason,
                    "timestamp": now_iso,
                },
            )
        escalated_count += 1

    return escalated_count


def run_worker() -> None:
    """Run continuous SLA monitoring loop inside Flask app context."""
    from app import create_app

    app = create_app()
    poll_seconds = Config.SLA_WORKER_POLL_SECONDS
    with app.app_context():
        while True:
            check_overdue_tickets()
            time.sleep(poll_seconds)


if __name__ == "__main__":
    run_worker()
