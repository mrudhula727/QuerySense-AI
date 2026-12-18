"""SLA calculation and escalation check service (SRS FR-6.1 to FR-6.6)."""

from datetime import datetime, timedelta, timezone

# Illustrative default targets in minutes (company policies override these in DB)
DEFAULT_SLA_MINUTES: dict[str, tuple[int, int]] = {
    "Critical": (15, 120),
    "High": (60, 480),
    "Medium": (240, 1440),
    "Low": (1440, 4320),
}


def compute_sla_deadlines(
    created_at: datetime,
    priority: str,
    first_response_minutes: int | None = None,
    resolution_minutes: int | None = None,
) -> dict[str, datetime]:
    """Compute first-response and resolution deadlines (initial 24x7 calculation)."""
    default_resp, default_res = DEFAULT_SLA_MINUTES.get(priority, DEFAULT_SLA_MINUTES["Low"])
    resp_mins = first_response_minutes if first_response_minutes is not None else default_resp
    res_mins = resolution_minutes if resolution_minutes is not None else default_res

    return {
        "first_response_due_at": created_at + timedelta(minutes=resp_mins),
        "resolution_due_at": created_at + timedelta(minutes=res_mins),
    }


def evaluate_ticket_sla(
    due_at: datetime,
    now: datetime | None = None,
    is_paused: bool = False,
) -> dict[str, object]:
    """Calculate remaining seconds and overdue flag for a ticket SLA target."""
    current = now or datetime.now(timezone.utc).replace(tzinfo=None)
    if is_paused:
        return {"is_overdue": False, "remaining_seconds": None, "paused": True}

    remaining = int((due_at - current).total_seconds())
    return {
        "is_overdue": remaining < 0,
        "remaining_seconds": remaining,
        "paused": False,
    }
