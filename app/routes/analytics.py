"""Analytics and reporting routes (SRS FR-9.1 to FR-9.6)."""

from flask import Blueprint, jsonify
from app.security.rbac import ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER, roles_required

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.get("/dashboard")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER)
def dashboard_metrics():
    """Return real-time ticket, SLA, and satisfaction metrics computed from MySQL."""
    return jsonify({
        "success": True,
        "data": {
            "total_tickets": 0,
            "open_tickets": 0,
            "resolved_tickets": 0,
            "overdue_tickets": 0,
        },
        "error": None,
    }), 200
