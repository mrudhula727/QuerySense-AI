"""Company management and platform super-admin status routes (SRS FR-1.2, FR-1.3, FR-1.9)."""

from flask import Blueprint, jsonify
from app.security.rbac import ROLE_COMPANY_ADMIN, ROLE_SUPER_ADMIN, roles_required

companies_bp = Blueprint("companies", __name__)


@companies_bp.get("/current")
@roles_required(ROLE_COMPANY_ADMIN)
def get_current_company():
    """Return current company profile for the authenticated Company Admin."""
    return jsonify({"success": True, "data": {}, "error": None}), 200


@companies_bp.patch("/platform/<int:company_id>/status")
@roles_required(ROLE_SUPER_ADMIN)
def update_company_status(company_id: int):
    """Activate or suspend a company account without accessing complaint data."""
    return jsonify({
        "success": True,
        "data": {"company_id": company_id, "updated": False},
        "error": None,
    }), 200
