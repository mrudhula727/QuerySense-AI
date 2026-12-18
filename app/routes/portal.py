"""Web UI page routes for Customer Portal, Agent Workspace, and Admin Dashboard (SRS IR-1)."""

from flask import Blueprint, render_template

portal_bp = Blueprint("portal", __name__)


@portal_bp.get("/")
def home():
    """Render landing / Customer Portal entry page."""
    return render_template("customer/portal.html")


@portal_bp.get("/login")
def login_page():
    """Render login page."""
    return render_template("auth/login.html")


@portal_bp.get("/agent")
def agent_workspace():
    """Render Support Agent Workspace."""
    return render_template("agent/workspace.html")


@portal_bp.get("/admin")
def admin_dashboard():
    """Render Company Admin Dashboard."""
    return render_template("admin/dashboard.html")
