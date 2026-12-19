"""Email notification outbox builder and SMTP transport (SRS FR-5.1 to FR-5.9, DR-4)."""

import json
import smtplib
from email.message import EmailMessage
from typing import Any
from app.repositories.outbox_repository import OutboxRepository

_outbox_repo = OutboxRepository()


def build_event_key(event_type: str, ticket_id: int, recipient_type: str, recipient_email: str, suffix: str = "") -> str:
    """Create a deterministic idempotency key to prevent duplicate email sends."""
    base = f"{event_type}:{ticket_id}:{recipient_type}:{recipient_email.strip().lower()}"
    return f"{base}:{suffix}" if suffix else base


def build_resolution_payload(
    ticket_code: str,
    subject: str,
    resolution_summary: str,
    department_name: str,
    agent_name: str,
    category: str,
    timestamp_iso: str,
    feedback_url: str = "",
) -> str:
    """Serialize structured notification payload for customer & department resolution emails."""
    return json.dumps({
        "ticket_code": ticket_code,
        "issue_summary": subject,
        "resolution_summary": resolution_summary,
        "department": department_name,
        "assigned_agent": agent_name,
        "category": category,
        "timestamp": timestamp_iso,
        "feedback_url": feedback_url,
    })


def enqueue_notification_safe(
    event_key: str,
    company_id: int,
    ticket_id: int | None,
    event_type: str,
    recipient_email: str,
    recipient_type: str,
    payload: dict[str, Any],
) -> None:
    """Enqueue an outbox notification without crashing or rolling back ticket operations (FR-2.8)."""
    try:
        _outbox_repo.enqueue_event(
            event_key=event_key,
            company_id=company_id,
            ticket_id=ticket_id,
            event_type=event_type,
            recipient_email=recipient_email.strip(),
            recipient_type=recipient_type,
            payload_json=json.dumps(payload),
        )
    except Exception:
        pass


def format_notification_email(event_type: str, recipient_type: str, payload: dict[str, Any]) -> tuple[str, str]:
    """Build email subject and body compliant with SRS FR-5.3 and FR-5.4."""
    code = payload.get("ticket_code", "N/A")
    issue = payload.get("issue_summary", "")
    ts = payload.get("timestamp", "")

    if event_type == "ticket_resolved":
        resolution = payload.get("resolution_summary", "")
        if recipient_type == "customer":
            subject = f"[{code}] Your Support Ticket Has Been Resolved"
            body = (
                f"Ticket ID: {code}\n"
                f"Issue Summary: {issue}\n"
                f"Resolution Summary: {resolution}\n"
                f"Resolved At: {ts}\n\n"
                f"Feedback Link: {payload.get('feedback_url', '/')} \n"
                "If your issue persists, you may reply to this ticket or request reopening in the Customer Portal."
            )
            return subject, body

        subject = f"[{code}] Department Resolution Notice"
        body = (
            f"Ticket ID: {code}\n"
            f"Department: {payload.get('department', 'Unassigned')}\n"
            f"Assigned Agent: {payload.get('assigned_agent', 'Unassigned')}\n"
            f"Category: {payload.get('category', 'Uncategorized')}\n"
            f"Resolution Summary: {resolution}\n"
            f"Timestamp: {ts}\n"
        )
        return subject, body

    subject = f"[{code}] Ticket Notification: {event_type.replace('_', ' ').title()}"
    lines = [f"Ticket ID: {code}", f"Event: {event_type}"]
    if issue:
        lines.append(f"Issue Summary: {issue}")
    if payload.get("message"):
        lines.append(f"Details: {payload['message']}")
    if ts:
        lines.append(f"Timestamp: {ts}")
    return subject, "\n".join(lines)


def send_smtp_email(smtp_cfg: dict[str, Any], recipient: str, subject: str, body: str) -> str:
    """Send an email over SMTP, or record dry-run if no live SMTP server is configured."""
    host = (smtp_cfg.get("host") or "").strip()
    if not host or host == "smtp.example.com":
        # Dry-run mode for demo/development environments without live SMTP credentials
        return "dry_run_sent"

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_cfg["default_sender"]
    msg["To"] = recipient
    msg.set_content(body)

    with smtplib.SMTP(host, int(smtp_cfg["port"]), timeout=15) as server:
        if smtp_cfg.get("use_tls", True):
            server.starttls()
        if smtp_cfg.get("username") and smtp_cfg.get("password"):
            server.login(smtp_cfg["username"], smtp_cfg["password"])
        server.send_message(msg)
    return "smtp_sent"
