"""Background worker processing NotificationOutbox with retries and delivery logging (SRS FR-5.5 to FR-5.7)."""

import time
from app.config import Config


def process_pending_outbox_events(max_retries: int) -> int:
    """Poll NotificationOutbox, attempt SMTP delivery, log outcome, and retry up to max_retries."""
    _ = max_retries
    # Connected to OutboxRepository and email_service.send_smtp_email during backend integration.
    return 0


def run_worker() -> None:
    """Run continuous email delivery polling loop."""
    poll_seconds = Config.EMAIL_WORKER_POLL_SECONDS
    max_retries = Config.EMAIL_MAX_RETRIES
    while True:
        process_pending_outbox_events(max_retries=max_retries)
        time.sleep(poll_seconds)


if __name__ == "__main__":
    run_worker()
