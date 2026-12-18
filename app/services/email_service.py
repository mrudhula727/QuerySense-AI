"""Email notification outbox builder and SMTP transport (SRS FR-5.1 to FR-5.9, DR-4)."""

import json
import smtplib
from email.message import EmailMessage
from typing import Any


def build_event_key(event_type: str, ticket_id: int, recipient_type: str, recipient_email: str) -> str:
    """Create a deterministic idempotency key to prevent duplicate email sends."""
    return f"{event_type}:{ticket_id}:{recipient_type}:{recipient_email.strip().lower()}"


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


def send_smtp_email(smtp_cfg: dict[str, Any], recipient: str, subject: str, body: str) -> None:
    """Send an email over SMTP using credentials provided via environment configuration."""
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_cfg["default_sender"]
    msg["To"] = recipient
    msg.set_content(body)

    with smtplib.SMTP(smtp_cfg["host"], int(smtp_cfg["port"]), timeout=15) as server:
        if smtp_cfg.get("use_tls", True):
            server.starttls()
        if smtp_cfg.get("username") and smtp_cfg.get("password"):
            server.login(smtp_cfg["username"], smtp_cfg["password"])
        server.send_message(msg)
