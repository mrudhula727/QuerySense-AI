"""Authentication and tenant onboarding routes (SRS FR-1.1, FR-1.4, FR-1.5)."""

from flask import Blueprint, jsonify, request, session
from app.security.auth import login_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/register-company")
def register_company():
    """Register a new tenant company and initial company administrator."""
    payload = request.get_json(silent=True) or {}
    return jsonify({
        "success": False,
        "data": None,
        "error": {
            "code": "NOT_IMPLEMENTED",
            "message": "Company registration endpoint scaffolded; connect to MySQL repository.",
            "received_keys": sorted(payload.keys()),
        },
    }), 501


@auth_bp.post("/login")
def login():
    """Authenticate a user and store session claims."""
    payload = request.get_json(silent=True) or {}
    _ = payload
    return jsonify({
        "success": False,
        "data": None,
        "error": {"code": "NOT_IMPLEMENTED", "message": "Login endpoint scaffolded."},
    }), 501


@auth_bp.post("/logout")
@login_required
def logout():
    """Clear the authenticated user session."""
    session.clear()
    return jsonify({"success": True, "data": {"logged_out": True}, "error": None}), 200
