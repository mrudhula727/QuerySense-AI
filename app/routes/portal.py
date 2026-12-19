"""Web UI page routes for Customer Portal, Agent Workspace, Admin Dashboard, and Super Admin (SRS IR-1)."""

from flask import Blueprint, render_template

portal_bp = Blueprint("portal", __name__)


@portal_bp.get("/")
def home():
    """Render Customer Self-Service Portal."""
    return render_template("customer/portal.html")


@portal_bp.get("/login")
@portal_bp.get("/auth/login")
def login_page():
    """Render Sign In / Registration / Company Onboarding page."""
    return render_template("auth/login.html")


@portal_bp.get("/agent")
def agent_workspace():
    """Render Support Agent Workspace."""
    return render_template("agent/workspace.html")


@portal_bp.get("/admin")
def admin_dashboard():
    """Render Company Admin & Department Manager Dashboard."""
    return render_template("admin/dashboard.html")


@portal_bp.get("/platform")
def platform_admin():
    """Render Platform Super Administrator Console."""
    return render_template("admin/platform.html")
