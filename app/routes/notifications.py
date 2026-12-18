"""Email notification settings and delivery log routes (SRS FR-5.6, FR-5.8)."""

from flask import Blueprint, jsonify
from app.security.rbac import ROLE_COMPANY_ADMIN, roles_required

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.get("/logs")
@roles_required(ROLE_COMPANY_ADMIN)
def list_notification_logs():
    """Inspect notification outbox and email delivery attempt history."""
    return jsonify({"success": True, "data": [], "error": None}), 200
