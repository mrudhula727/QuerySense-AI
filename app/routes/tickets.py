"""Ticket submission, agent workflow, and resolution routes (SRS FR-2.x, FR-3.x, FR-8.x)."""

from flask import Blueprint, jsonify, request
from app.security.auth import login_required
from app.security.rbac import (
    ROLE_COMPANY_ADMIN,
    ROLE_CUSTOMER,
    ROLE_DEPARTMENT_MANAGER,
    ROLE_SUPPORT_AGENT,
    roles_required,
)
from app.security.tenant import get_current_company_id
from app.security.validators import validate_ticket_payload
from app.services.ticket_service import generate_ticket_code, run_advisory_analysis

tickets_bp = Blueprint("tickets", __name__)


@tickets_bp.post("/")
@roles_required(ROLE_CUSTOMER)
def submit_ticket():
    """Validate complaint input, generate a ticket ID, and run non-blocking AI advisory analysis."""
    payload = request.get_json(silent=True) or {}
    is_valid, errors = validate_ticket_payload(payload)
    if not is_valid:
        return jsonify({
            "success": False,
            "data": None,
            "error": {"code": "VALIDATION_ERROR", "message": "Invalid complaint payload.", "details": errors},
        }), 400

    company_id = get_current_company_id() or 0
    advisory = run_advisory_analysis(
        company_id=company_id,
        subject=payload["subject"],
        description=payload["description"],
    )
    ticket_code = generate_ticket_code()

    return jsonify({
        "success": True,
        "data": {
            "ticket_code": ticket_code,
            "status": "New",
            "ai_suggestions": advisory,
        },
        "error": None,
    }), 201


@tickets_bp.get("/")
@login_required
@roles_required(ROLE_CUSTOMER, ROLE_SUPPORT_AGENT, ROLE_DEPARTMENT_MANAGER, ROLE_COMPANY_ADMIN)
def list_tickets():
    """List tenant-scoped tickets."""
    return jsonify({"success": True, "data": [], "error": None}), 200
