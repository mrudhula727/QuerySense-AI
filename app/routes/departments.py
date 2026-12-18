"""Department and agent management routes (SRS FR-1.6, FR-4.1 to FR-4.5)."""

from flask import Blueprint, jsonify
from app.security.rbac import ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER, roles_required

departments_bp = Blueprint("departments", __name__)


@departments_bp.get("/")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER)
def list_departments():
    """List departments scoped to the current tenant."""
    return jsonify({"success": True, "data": [], "error": None}), 200
