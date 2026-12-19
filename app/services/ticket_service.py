"""Ticket workflow orchestration service (SRS FR-2.1 to FR-2.8, Section 7.1, 7.2)."""

from datetime import datetime, timezone
from typing import Any
import uuid

from ml.predictor import predict_category
from app.models.enums import (
    ALLOWED_STATUS_TRANSITIONS,
    TICKET_STATUS_ASSIGNED,
    TICKET_STATUS_ESCALATED,
    TICKET_STATUS_IN_PROGRESS,
    TICKET_STATUS_NEW,
    TICKET_STATUS_RESOLVED,
    TICKET_STATUS_WAITING,
)
from app.repositories.company_repository import CompanyRepository
from app.repositories.kb_repository import KBRepository
from app.repositories.ticket_repository import TicketRepository
from app.repositories.user_repository import UserRepository
from app.security.audit import record_audit_event
from app.security.rbac import ROLE_CUSTOMER
from app.services.assignment_service import suggest_assignment
from app.services.email_service import build_event_key, enqueue_notification_safe
from app.services.kb_service import recommend_entries
from app.services.priority_service import suggest_priority
from app.services.similarity_service import find_similar_tickets
from app.services.sla_service import compute_sla_deadlines, evaluate_ticket_sla

_ticket_repo = TicketRepository()
_company_repo = CompanyRepository()
_user_repo = UserRepository()
_kb_repo = KBRepository()


def generate_ticket_code(company_code: str = "QS") -> str:
    """Generate a unique human-readable ticket identifier."""
    short_hex = uuid.uuid4().hex[:8].upper()
    return f"{company_code.upper()}-{short_hex}"


def run_advisory_analysis(company_id: int, subject: str, description: str) -> dict[str, Any]:
    """Run ML category prediction and priority suggestion safely.

    Failures in ML prediction must never block or roll back ticket creation (FR-2.8).
    """
    combined_text = f"{subject}. {description}".strip()
    try:
        ml_result = predict_category(combined_text)
    except Exception:
        ml_result = {
            "predicted_category": None,
            "confidence": None,
            "needs_manual_review": True,
            "model_version": "unavailable",
            "status": "unavailable",
        }

    try:
        company_rules = _company_repo.get_priority_rules(company_id) if company_id else None
    except Exception:
        company_rules = None

    priority_result = suggest_priority(
        company_id=company_id,
        subject=subject,
        description=description,
        predicted_category=ml_result.get("predicted_category"),
        company_rules=company_rules,
    )

    return {
        "ai_category_suggestion": ml_result,
        "ai_priority_suggestion": priority_result,
        "is_verified": False,
    }


def create_customer_ticket(
    company_id: int,
    customer_id: int,
    customer_email: str,
    subject: str,
    description: str,
) -> dict[str, Any]:
    """Create a complaint ticket, persist advisory AI predictions, SLA deadlines, history, and outbox event."""
    company = _company_repo.get_by_id(company_id)
    tenant_code = company["tenant_code"] if company else "QS"
    ticket_code = generate_ticket_code(tenant_code)

    advisory = run_advisory_analysis(company_id=company_id, subject=subject, description=description)
    ml_cat = advisory["ai_category_suggestion"].get("predicted_category")
    sug_pri = advisory["ai_priority_suggestion"].get("suggested_priority", "Medium")

    # Suggest department & least-loaded agent
    mappings = _company_repo.get_category_mappings(company_id)
    workloads = _user_repo.get_agent_workloads(company_id)
    assign_sug = suggest_assignment(company_id, ml_cat, category_mappings=mappings, agent_workloads=workloads)

    sla_policy = _company_repo.get_sla_policy_for_priority(company_id, sug_pri) or {}
    now_utc = datetime.now(timezone.utc)
    deadlines = compute_sla_deadlines(
        created_at=now_utc,
        priority=sug_pri,
        first_response_minutes=sla_policy.get("first_response_minutes"),
        resolution_minutes=sla_policy.get("resolution_minutes"),
    )

    initial_status = TICKET_STATUS_ASSIGNED if assign_sug["agent_id"] else TICKET_STATUS_NEW
    ticket = _ticket_repo.create_ticket(
        company_id=company_id,
        ticket_code=ticket_code,
        customer_id=customer_id,
        department_id=assign_sug["department_id"],
        assigned_agent_id=assign_sug["agent_id"],
        subject=subject,
        description=description,
        category=ml_cat,
        priority=sug_pri,
        status=initial_status,
        first_response_due_at=deadlines["first_response_due_at"],
        resolution_due_at=deadlines["resolution_due_at"],
    )

    _ticket_repo.save_prediction(
        company_id=company_id,
        ticket_id=ticket["id"],
        predicted_category=ml_cat,
        confidence=advisory["ai_category_suggestion"].get("confidence"),
        needs_manual_review=bool(advisory["ai_category_suggestion"].get("needs_manual_review")),
        suggested_priority=sug_pri,
        matched_priority_rule=advisory["ai_priority_suggestion"].get("matched_rule"),
        suggested_department_id=assign_sug["department_id"],
        model_version=advisory["ai_category_suggestion"].get("model_version"),
    )

    _ticket_repo.add_history(company_id, ticket["id"], customer_id, "status", None, initial_status)
    if assign_sug["department_id"]:
        _ticket_repo.add_history(company_id, ticket["id"], None, "suggested_department_id", None, assign_sug["department_id"])

    ts_iso = now_utc.isoformat()
    enqueue_notification_safe(
        event_key=build_event_key("ticket_submitted", ticket["id"], "customer", customer_email),
        company_id=company_id,
        ticket_id=ticket["id"],
        event_type="ticket_submitted",
        recipient_email=customer_email,
        recipient_type="customer",
        payload={"ticket_code": ticket_code, "issue_summary": subject, "timestamp": ts_iso},
    )

    record_audit_event(company_id, customer_id, "ticket.created", "Tickets", ticket["id"], {"ticket_code": ticket_code})
    return {"ticket": ticket, "ai_suggestions": advisory, "assignment_suggestion": assign_sug}


def get_ticket_workspace_detail(
    company_id: int,
    ticket_id: int,
    viewer_role: str,
    viewer_user_id: int,
) -> dict[str, Any] | None:
    """Assemble verified ticket data separately from AI suggestions, similarity, KB, SLA, and history."""
    ticket = _ticket_repo.get_by_id(company_id, ticket_id)
    if not ticket:
        return None
    if viewer_role == ROLE_CUSTOMER and int(ticket["customer_id"]) != int(viewer_user_id):
        raise PermissionError("Customers may only access their own tickets.")

    include_internal = viewer_role != ROLE_CUSTOMER
    responses = _ticket_repo.get_responses(company_id, ticket_id, include_internal=include_internal)
    history = _ticket_repo.get_history(company_id, ticket_id)
    attachments = _ticket_repo.get_attachments(company_id, ticket_id)
    feedback = _ticket_repo.get_feedback(company_id, ticket_id)
    escalations = _ticket_repo.get_escalations(company_id, ticket_id)
    prediction = _ticket_repo.get_prediction(company_id, ticket_id)

    sla_info = None
    if ticket.get("resolution_due_at"):
        due = ticket["resolution_due_at"]
        if getattr(due, "tzinfo", None) is not None:
            due = due.replace(tzinfo=None)
        sla_info = evaluate_ticket_sla(due, is_paused=(ticket["status"] == TICKET_STATUS_WAITING))

    similar_tickets: list[dict[str, Any]] = []
    kb_recommendations: list[dict[str, Any]] = []
    if viewer_role != ROLE_CUSTOMER:
        historical = _ticket_repo.list_historical_for_similarity(company_id, exclude_ticket_id=ticket_id)
        query_text = f"{ticket['subject']} {ticket['description']}"
        similar_tickets = find_similar_tickets(company_id, query_text, historical)
        kb_entries = _kb_repo.list_entries(company_id, public_only=False)
        kb_recommendations = recommend_entries(company_id, ticket.get("category"), query_text, kb_entries)

    return {
        "ticket": ticket,
        "ai_suggestions": prediction,
        "similar_complaints": similar_tickets,
        "kb_recommendations": kb_recommendations,
        "responses": responses,
        "attachments": attachments,
        "history": history,
        "sla": sla_info,
        "escalations": escalations,
        "feedback": feedback,
    }


def update_ticket_by_agent(
    company_id: int,
    ticket_id: int,
    actor_user_id: int,
    payload: dict[str, Any],
) -> tuple[dict[str, Any] | None, str | None]:
    """Allow agents/managers to review AI suggestions, override fields, assign, and transition status."""
    ticket = _ticket_repo.get_by_id(company_id, ticket_id)
    if not ticket:
        return None, "Ticket not found."

    updates: dict[str, Any] = {}
    new_status = payload.get("status")
    if new_status and new_status != ticket["status"]:
        allowed_next = ALLOWED_STATUS_TRANSITIONS.get(ticket["status"], set())
        if new_status not in allowed_next and new_status != TICKET_STATUS_ESCALATED:
            return None, f"Invalid status transition from '{ticket['status']}' to '{new_status}'."
        updates["status"] = new_status

    for field in ("category", "priority", "department_id", "assigned_agent_id"):
        if field in payload and payload[field] != ticket.get(field):
            updates[field] = payload[field]

    if "category" in payload or "priority" in payload or payload.get("verify_ai"):
        updates["is_ai_verified"] = True
        _ticket_repo.record_prediction_review(
            company_id=company_id,
            ticket_id=ticket_id,
            corrected_category=payload.get("category", ticket.get("category")),
            corrected_priority=payload.get("priority", ticket.get("priority")),
            reviewed_by_user_id=actor_user_id,
        )

    if updates.get("assigned_agent_id") and "status" not in updates and ticket["status"] == TICKET_STATUS_NEW:
        updates["status"] = TICKET_STATUS_ASSIGNED

    updated = _ticket_repo.update_ticket_fields(company_id, ticket_id, updates)
    for field, new_val in updates.items():
        if field == "is_ai_verified":
            continue
        _ticket_repo.add_history(company_id, ticket_id, actor_user_id, field, ticket.get(field), new_val)

    if updates.get("assigned_agent_id"):
        agent = _user_repo.get_by_id(int(updates["assigned_agent_id"]))
        if agent and agent.get("email"):
            enqueue_notification_safe(
                event_key=build_event_key("ticket_assigned", ticket_id, "internal", agent["email"], str(updates["assigned_agent_id"])),
                company_id=company_id,
                ticket_id=ticket_id,
                event_type="ticket_assigned",
                recipient_email=agent["email"],
                recipient_type="internal",
                payload={"ticket_code": ticket["ticket_code"], "issue_summary": ticket["subject"], "timestamp": datetime.now(timezone.utc).isoformat()},
            )

    record_audit_event(company_id, actor_user_id, "ticket.updated", "Tickets", ticket_id, {"fields": list(updates.keys())})
    return updated, None


def resolve_ticket_workflow(
    company_id: int,
    ticket_id: int,
    actor_user_id: int,
    resolution_summary: str,
) -> tuple[dict[str, Any] | None, str | None]:
    """Resolve a ticket, record history, and enqueue customer + department resolution emails (Section 7.2)."""
    ticket = _ticket_repo.get_by_id(company_id, ticket_id)
    if not ticket:
        return None, "Ticket not found."
    if not resolution_summary.strip():
        return None, "Resolution summary is required."

    now_utc = datetime.now(timezone.utc)
    updates = {
        "status": TICKET_STATUS_RESOLVED,
        "resolution_summary": resolution_summary.strip(),
        "resolved_at": now_utc,
    }
    if not ticket.get("first_responded_at"):
        updates["first_responded_at"] = now_utc

    updated = _ticket_repo.update_ticket_fields(company_id, ticket_id, updates)
    _ticket_repo.add_history(company_id, ticket_id, actor_user_id, "status", ticket["status"], TICKET_STATUS_RESOLVED)

    actor = _user_repo.get_by_id(actor_user_id)
    agent_name = (actor["full_name"] if actor else None) or ticket.get("assigned_agent_name") or "Support Agent"
    dept_name = ticket.get("department_name") or "General Support"
    ts_iso = now_utc.isoformat()
    common_payload = {
        "ticket_code": ticket["ticket_code"],
        "issue_summary": ticket["subject"],
        "resolution_summary": resolution_summary.strip(),
        "department": dept_name,
        "assigned_agent": agent_name,
        "category": ticket.get("category") or "Uncategorized",
        "timestamp": ts_iso,
        "feedback_url": f"/?ticket={ticket_id}#feedback",
    }

    if ticket.get("customer_email"):
        enqueue_notification_safe(
            event_key=build_event_key("ticket_resolved", ticket_id, "customer", ticket["customer_email"]),
            company_id=company_id,
            ticket_id=ticket_id,
            event_type="ticket_resolved",
            recipient_email=ticket["customer_email"],
            recipient_type="customer",
            payload=common_payload,
        )

    for dept_email in _user_repo.get_department_notification_recipients(company_id, ticket.get("department_id")):
        enqueue_notification_safe(
            event_key=build_event_key("ticket_resolved", ticket_id, "department", dept_email),
            company_id=company_id,
            ticket_id=ticket_id,
            event_type="ticket_resolved",
            recipient_email=dept_email,
            recipient_type="department",
            payload=common_payload,
        )

    record_audit_event(company_id, actor_user_id, "ticket.resolved", "Tickets", ticket_id)
    return updated, None


def reopen_ticket_workflow(
    company_id: int,
    ticket_id: int,
    customer_id: int,
    reason: str = "",
) -> tuple[dict[str, Any] | None, str | None]:
    """Reopen a Resolved ticket when company policy permits (FR-2.7, FR-7.4)."""
    company = _company_repo.get_by_id(company_id)
    if not company or not company.get("allow_reopen", True):
        return None, "This company does not permit reopening resolved tickets."

    ticket = _ticket_repo.get_by_id(company_id, ticket_id)
    if not ticket or int(ticket["customer_id"]) != int(customer_id):
        return None, "Ticket not found."
    if ticket["status"] != TICKET_STATUS_RESOLVED:
        return None, "Only Resolved tickets can be reopened."

    new_reopen_count = int(ticket.get("reopen_count") or 0) + 1
    updated = _ticket_repo.update_ticket_fields(
        company_id,
        ticket_id,
        {"status": TICKET_STATUS_IN_PROGRESS, "reopen_count": new_reopen_count},
    )
    _ticket_repo.add_history(company_id, ticket_id, customer_id, "status", TICKET_STATUS_RESOLVED, TICKET_STATUS_IN_PROGRESS)
    if reason.strip():
        _ticket_repo.add_response(company_id, ticket_id, customer_id, f"[Reopen Request] {reason.strip()}", is_internal_note=False)

    for recipient in _user_repo.get_department_notification_recipients(company_id, ticket.get("department_id")):
        enqueue_notification_safe(
            event_key=build_event_key("ticket_reopened", ticket_id, "internal", recipient, str(new_reopen_count)),
            company_id=company_id,
            ticket_id=ticket_id,
            event_type="ticket_reopened",
            recipient_email=recipient,
            recipient_type="internal",
            payload={"ticket_code": ticket["ticket_code"], "issue_summary": ticket["subject"], "message": reason.strip(), "timestamp": datetime.now(timezone.utc).isoformat()},
        )

    record_audit_event(company_id, customer_id, "ticket.reopened", "Tickets", ticket_id)
    return updated, None
