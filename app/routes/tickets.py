"""Ticket submission, agent workspace, attachments, resolution, reopen, and feedback routes (SRS FR-2.x, FR-3.x, FR-8.x)."""

from datetime import datetime, timezone
from pathlib import Path
import uuid
from flask import Blueprint, current_app, request, send_from_directory, session

from app.models.enums import TICKET_STATUS_ESCALATED, TICKET_STATUS_IN_PROGRESS, TICKET_STATUS_WAITING
from app.repositories.ticket_repository import TicketRepository
from app.repositories.user_repository import UserRepository
from app.routes.helpers import err, ok
from app.security.audit import record_audit_event
from app.security.rbac import (
    ROLE_COMPANY_ADMIN,
    ROLE_CUSTOMER,
    ROLE_DEPARTMENT_MANAGER,
    ROLE_SUPPORT_AGENT,
    roles_required,
)
from app.security.tenant import get_current_company_id
from app.security.validators import is_allowed_filename, validate_ticket_payload
from app.services.email_service import build_event_key, enqueue_notification_safe
from app.services.ticket_service import (
    create_customer_ticket,
    get_ticket_workspace_detail,
    reopen_ticket_workflow,
    resolve_ticket_workflow,
    update_ticket_by_agent,
)

tickets_bp = Blueprint("tickets", __name__)
_ticket_repo = TicketRepository()
_user_repo = UserRepository()

STAFF_ROLES = (ROLE_SUPPORT_AGENT, ROLE_DEPARTMENT_MANAGER, ROLE_COMPANY_ADMIN)


@tickets_bp.post("/")
@roles_required(ROLE_CUSTOMER)
def submit_ticket():
    """Validate complaint input, create ticket, run non-blocking AI advisory analysis, and enqueue email."""
    payload = request.get_json(silent=True) or {}
    is_valid, errors = validate_ticket_payload(payload)
    if not is_valid:
        return err("VALIDATION_ERROR", "Invalid complaint payload.", 400, details=errors)

    company_id = get_current_company_id()
    if not company_id:
        return err("FORBIDDEN", "Tenant context missing.", 403)

    result = create_customer_ticket(
        company_id=company_id,
        customer_id=session["user_id"],
        customer_email=session.get("email", ""),
        subject=payload["subject"],
        description=payload["description"],
    )
    return ok(result, status=201)


@tickets_bp.get("/")
@roles_required(ROLE_CUSTOMER, *STAFF_ROLES)
def list_tickets():
    """List tenant-scoped tickets filtered by role and optional queue."""
    company_id = get_current_company_id()
    role = session.get("role")
    status_filter = request.args.get("status")
    queue = request.args.get("queue", "all")

    if role == ROLE_CUSTOMER:
        tickets = _ticket_repo.list_tickets(company_id, customer_id=session["user_id"], status=status_filter)
    elif queue == "assigned":
        tickets = _ticket_repo.list_tickets(company_id, assigned_agent_id=session["user_id"], status=status_filter)
    elif queue == "unassigned":
        tickets = _ticket_repo.list_tickets(company_id, unassigned_only=True, status=status_filter)
    else:
        tickets = _ticket_repo.list_tickets(company_id, status=status_filter)

    return ok(tickets)


@tickets_bp.get("/<int:ticket_id>")
@roles_required(ROLE_CUSTOMER, *STAFF_ROLES)
def get_ticket_detail(ticket_id: int):
    """Fetch full ticket detail with separate AI advisory suggestions, similarity, KB, and history."""
    company_id = get_current_company_id()
    try:
        detail = get_ticket_workspace_detail(
            company_id=company_id,
            ticket_id=ticket_id,
            viewer_role=session["role"],
            viewer_user_id=session["user_id"],
        )
    except PermissionError:
        return err("FORBIDDEN", "Customers may only view their own tickets.", 403)

    if not detail:
        return err("NOT_FOUND", "Ticket not found.", 404)
    return ok(detail)


@tickets_bp.patch("/<int:ticket_id>")
@roles_required(*STAFF_ROLES)
def update_ticket(ticket_id: int):
    """Review/correct AI suggestions, update priority/category/department/agent/status."""
    company_id = get_current_company_id()
    payload = request.get_json(silent=True) or {}
    updated, error_msg = update_ticket_by_agent(company_id, ticket_id, session["user_id"], payload)
    if error_msg:
        status_code = 404 if error_msg == "Ticket not found." else 400
        return err("TICKET_UPDATE_ERROR", error_msg, status_code)
    return ok(updated)


@tickets_bp.post("/<int:ticket_id>/responses")
@roles_required(ROLE_CUSTOMER, *STAFF_ROLES)
def add_ticket_response(ticket_id: int):
    """Add a customer/agent reply or an agent-only internal note (FR-2.4)."""
    company_id = get_current_company_id()
    ticket = _ticket_repo.get_by_id(company_id, ticket_id)
    if not ticket:
        return err("NOT_FOUND", "Ticket not found.", 404)

    role = session["role"]
    if role == ROLE_CUSTOMER and int(ticket["customer_id"]) != int(session["user_id"]):
        return err("FORBIDDEN", "Access denied.", 403)

    payload = request.get_json(silent=True) or {}
    body = (payload.get("body") or "").strip()
    if not body:
        return err("VALIDATION_ERROR", "Response body cannot be empty.", 400)

    is_internal = bool(payload.get("is_internal_note", False))
    if role == ROLE_CUSTOMER:
        is_internal = False

    resp = _ticket_repo.add_response(company_id, ticket_id, session["user_id"], body, is_internal)

    # Track first agent response timestamp and notify customer on public agent reply
    if role != ROLE_CUSTOMER and not is_internal:
        now_utc = datetime.now(timezone.utc)
        updates = {}
        if not ticket.get("first_responded_at"):
            updates["first_responded_at"] = now_utc
        if payload.get("needs_more_info"):
            updates["status"] = TICKET_STATUS_WAITING
        elif ticket["status"] in ("New", "Assigned"):
            updates["status"] = TICKET_STATUS_IN_PROGRESS
        if updates:
            _ticket_repo.update_ticket_fields(company_id, ticket_id, updates)

        if ticket.get("customer_email"):
            event_type = "needs_info" if payload.get("needs_more_info") else "agent_replied"
            enqueue_notification_safe(
                event_key=build_event_key(event_type, ticket_id, "customer", ticket["customer_email"], str(resp["id"])),
                company_id=company_id,
                ticket_id=ticket_id,
                event_type=event_type,
                recipient_email=ticket["customer_email"],
                recipient_type="customer",
                payload={"ticket_code": ticket["ticket_code"], "issue_summary": ticket["subject"], "message": body, "timestamp": now_utc.isoformat()},
            )

    return ok(resp, status=201)


@tickets_bp.post("/<int:ticket_id>/attachments")
@roles_required(ROLE_CUSTOMER, *STAFF_ROLES)
def upload_attachment(ticket_id: int):
    """Upload a permitted attachment subject to type and size limits (FR-2.5, NFR-6)."""
    company_id = get_current_company_id()
    ticket = _ticket_repo.get_by_id(company_id, ticket_id)
    if not ticket:
        return err("NOT_FOUND", "Ticket not found.", 404)
    if session["role"] == ROLE_CUSTOMER and int(ticket["customer_id"]) != int(session["user_id"]):
        return err("FORBIDDEN", "Access denied.", 403)

    file_obj = request.files.get("file")
    if not file_obj or not file_obj.filename:
        return err("VALIDATION_ERROR", "File upload is required.", 400)

    allowed, safe_name = is_allowed_filename(file_obj.filename, current_app.config["ALLOWED_UPLOAD_EXTENSIONS"])
    if not allowed:
        return err("VALIDATION_ERROR", "File type not permitted.", 400)

    upload_dir = Path(current_app.config["UPLOAD_FOLDER"]) / f"company_{company_id}"
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}_{safe_name}"
    dest = upload_dir / stored_name
    file_obj.save(dest)
    size_bytes = dest.stat().st_size

    att = _ticket_repo.add_attachment(
        company_id=company_id,
        ticket_id=ticket_id,
        uploaded_by_user_id=session["user_id"],
        original_filename=safe_name,
        stored_filename=stored_name,
        content_type=file_obj.mimetype,
        size_bytes=size_bytes,
    )
    return ok(att, status=201)


@tickets_bp.get("/attachments/<int:attachment_id>")
@roles_required(ROLE_CUSTOMER, *STAFF_ROLES)
def download_attachment(attachment_id: int):
    """Download an attachment enforcing tenant and customer ownership checks."""
    company_id = get_current_company_id()
    att = _ticket_repo.get_attachment_by_id(company_id, attachment_id)
    if not att:
        return err("NOT_FOUND", "Attachment not found.", 404)
    ticket = _ticket_repo.get_by_id(company_id, att["ticket_id"])
    if session["role"] == ROLE_CUSTOMER and int(ticket["customer_id"]) != int(session["user_id"]):
        return err("FORBIDDEN", "Access denied.", 403)

    upload_dir = Path(current_app.config["UPLOAD_FOLDER"]) / f"company_{company_id}"
    return send_from_directory(upload_dir.resolve(), att["stored_filename"], as_attachment=True, download_name=att["original_filename"])


@tickets_bp.post("/<int:ticket_id>/resolve")
@roles_required(*STAFF_ROLES)
def resolve_ticket(ticket_id: int):
    """Submit a resolution summary, mark Resolved, and enqueue customer + department emails."""
    payload = request.get_json(silent=True) or {}
    resolution_summary = payload.get("resolution_summary") or ""
    updated, error_msg = resolve_ticket_workflow(
        company_id=get_current_company_id(),
        ticket_id=ticket_id,
        actor_user_id=session["user_id"],
        resolution_summary=resolution_summary,
    )
    if error_msg:
        return err("RESOLVE_ERROR", error_msg, 404 if error_msg == "Ticket not found." else 400)
    return ok(updated)


@tickets_bp.post("/<int:ticket_id>/reopen")
@roles_required(ROLE_CUSTOMER)
def reopen_ticket(ticket_id: int):
    """Request reopening a resolved ticket where company policy permits."""
    payload = request.get_json(silent=True) or {}
    updated, error_msg = reopen_ticket_workflow(
        company_id=get_current_company_id(),
        ticket_id=ticket_id,
        customer_id=session["user_id"],
        reason=payload.get("reason", ""),
    )
    if error_msg:
        return err("REOPEN_ERROR", error_msg, 400)
    return ok(updated)


@tickets_bp.post("/<int:ticket_id>/escalate")
@roles_required(ROLE_DEPARTMENT_MANAGER, ROLE_COMPANY_ADMIN)
def escalate_ticket(ticket_id: int):
    """Manually escalate a ticket and record escalation history (FR-6.3, FR-6.4)."""
    company_id = get_current_company_id()
    ticket = _ticket_repo.get_by_id(company_id, ticket_id)
    if not ticket:
        return err("NOT_FOUND", "Ticket not found.", 404)

    payload = request.get_json(silent=True) or {}
    reason = (payload.get("reason") or "Manual escalation by manager").strip()
    esc = _ticket_repo.add_escalation(company_id, ticket_id, reason, payload.get("escalated_to_user_id"))
    _ticket_repo.update_ticket_fields(company_id, ticket_id, {"status": TICKET_STATUS_ESCALATED})
    _ticket_repo.add_history(company_id, ticket_id, session["user_id"], "status", ticket["status"], TICKET_STATUS_ESCALATED)

    for recipient in _user_repo.get_department_notification_recipients(company_id, ticket.get("department_id")):
        enqueue_notification_safe(
            event_key=build_event_key("ticket_escalated", ticket_id, "internal", recipient, str(esc["id"])),
            company_id=company_id,
            ticket_id=ticket_id,
            event_type="ticket_escalated",
            recipient_email=recipient,
            recipient_type="internal",
            payload={"ticket_code": ticket["ticket_code"], "issue_summary": ticket["subject"], "message": reason, "timestamp": datetime.now(timezone.utc).isoformat()},
        )
    record_audit_event(company_id, session["user_id"], "ticket.escalated", "Tickets", ticket_id)
    return ok(esc, status=201)


@tickets_bp.post("/<int:ticket_id>/feedback")
@roles_required(ROLE_CUSTOMER)
def submit_feedback(ticket_id: int):
    """Submit 1-5 satisfaction rating and written feedback after resolution (FR-7.4, FR-10.1)."""
    company_id = get_current_company_id()
    ticket = _ticket_repo.get_by_id(company_id, ticket_id)
    if not ticket or int(ticket["customer_id"]) != int(session["user_id"]):
        return err("NOT_FOUND", "Ticket not found.", 404)
    if ticket["status"] not in ("Resolved", "Closed"):
        return err("VALIDATION_ERROR", "Feedback can only be submitted after ticket resolution.", 400)

    payload = request.get_json(silent=True) or {}
    try:
        rating = int(payload.get("rating"))
    except (TypeError, ValueError):
        return err("VALIDATION_ERROR", "Rating must be an integer between 1 and 5.", 400)
    if rating < 1 or rating > 5:
        return err("VALIDATION_ERROR", "Rating must be between 1 and 5.", 400)

    fb = _ticket_repo.add_feedback(company_id, ticket_id, session["user_id"], rating, payload.get("comments"))
    return ok(fb, status=201)
