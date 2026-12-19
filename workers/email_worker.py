"""Background worker processing NotificationOutbox with retries and delivery logging (SRS FR-5.5 to FR-5.7)."""

import json
import time
from flask import current_app
from app.config import Config
from app.repositories.outbox_repository import OutboxRepository
from app.services.email_service import format_notification_email, send_smtp_email

_outbox_repo = OutboxRepository()


def process_pending_outbox_events(max_retries: int = 3) -> int:
    """Poll NotificationOutbox, attempt SMTP delivery, log outcome, and retry up to max_retries."""
    pending = _outbox_repo.fetch_pending(limit=25)
    if not pending:
        return 0

    smtp_cfg = {
        "host": current_app.config.get("SMTP_HOST", ""),
        "port": current_app.config.get("SMTP_PORT", 587),
        "use_tls": current_app.config.get("SMTP_USE_TLS", True),
        "username": current_app.config.get("SMTP_USERNAME", ""),
        "password": current_app.config.get("SMTP_PASSWORD", ""),
        "default_sender": current_app.config.get("SMTP_DEFAULT_SENDER", "noreply@querysense.local"),
    }

    processed = 0
    for event in pending:
        payload = event["payload_json"]
        if isinstance(payload, str):
            payload = json.loads(payload)
        attempt_no = int(event["retry_count"]) + 1
        subject, body = format_notification_email(event["event_type"], event["recipient_type"], payload)

        try:
            send_smtp_email(smtp_cfg, event["recipient_email"], subject, body)
            _outbox_repo.mark_sent(event["id"])
            _outbox_repo.log_attempt(event["id"], event["company_id"], attempt_no, "sent")
            processed += 1
        except Exception as exc:
            _outbox_repo.mark_retry_or_failed(event["id"], attempt_no, max_retries, str(exc))
            _outbox_repo.log_attempt(event["id"], event["company_id"], attempt_no, "failed", str(exc))

    return processed


def run_worker() -> None:
    """Run continuous email delivery polling loop inside Flask app context."""
    from app import create_app

    app = create_app()
    poll_seconds = Config.EMAIL_WORKER_POLL_SECONDS
    max_retries = Config.EMAIL_MAX_RETRIES
    with app.app_context():
        while True:
            process_pending_outbox_events(max_retries=max_retries)
            time.sleep(poll_seconds)


if __name__ == "__main__":
    run_worker()
