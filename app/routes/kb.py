"""Knowledge Base routes (SRS FR-3.12 to FR-3.14, FR-7.3)."""

from flask import Blueprint, jsonify
from app.security.rbac import ROLE_COMPANY_ADMIN, roles_required

kb_bp = Blueprint("kb", __name__)


@kb_bp.get("/")
def list_kb_entries():
    """List public or tenant-scoped KB troubleshooting entries."""
    return jsonify({"success": True, "data": [], "error": None}), 200


@kb_bp.post("/")
@roles_required(ROLE_COMPANY_ADMIN)
def create_kb_entry():
    """Create a structured KB entry linked to a category."""
    return jsonify({"success": False, "data": None, "error": {"code": "NOT_IMPLEMENTED", "message": "KB creation scaffolded."}}), 501
