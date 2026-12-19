"""Web UI page routes with role-based access for each authority (SRS IR-1, NFR-2)."""

from functools import wraps
from flask import Blueprint, redirect, render_template, session, url_for

from app.security.rbac import (
    ROLE_COMPANY_ADMIN,
    ROLE_CUSTOMER,
    ROLE_DEPARTMENT_MANAGER,
    ROLE_SUPER_ADMIN,
    ROLE_SUPPORT_AGENT,
)

portal_bp = Blueprint("portal", __name__)

ROLE_HOME_ENDPOINTS = {
    ROLE_CUSTOMER: "portal.home",
    ROLE_SUPPORT_AGENT: "portal.agent_workspace",
    ROLE_DEPARTMENT_MANAGER: "portal.admin_dashboard",
    ROLE_COMPANY_ADMIN: "portal.admin_dashboard",
    ROLE_SUPER_ADMIN: "portal.platform_admin",
}


def _home_url_for_role(role: str | None) -> str:
    endpoint = ROLE_HOME_ENDPOINTS.get(role or "", "portal.login_page")
    return url_for(endpoint)


def page_roles_required(page_name: str, *allowed_roles: str):
    """Redirect unauthenticated visitors to login and deny unauthorized roles."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("portal.login_page"))
            role = session.get("role")
            if role not in allowed_roles:
                return (
                    render_template(
                        "errors/forbidden.html",
                        current_role=role or "unknown",
                        page_name=page_name,
                        home_url=_home_url_for_role(role),
                    ),
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


@portal_bp.get("/")
def home():
    """Render Customer Self-Service Portal or redirect each authority to its own workspace."""
    if "user_id" not in session:
        return redirect(url_for("portal.login_page"))
    role = session.get("role")
    if role != ROLE_CUSTOMER:
        return redirect(_home_url_for_role(role))
    return render_template("customer/portal.html")


@portal_bp.get("/login")
@portal_bp.get("/auth/login")
def login_page():
    """Render Sign In / Registration / Company Onboarding page."""
    if "user_id" in session:
        return redirect(_home_url_for_role(session.get("role")))
    return render_template("auth/login.html")


@portal_bp.get("/agent")
@page_roles_required(
    "Agent Workspace",
    ROLE_SUPPORT_AGENT,
    ROLE_DEPARTMENT_MANAGER,
    ROLE_COMPANY_ADMIN,
)
def agent_workspace():
    """Render Support Agent Workspace."""
    return render_template("agent/workspace.html")


@portal_bp.get("/admin")
@page_roles_required(
    "Admin Dashboard",
    ROLE_COMPANY_ADMIN,
    ROLE_DEPARTMENT_MANAGER,
)
def admin_dashboard():
    """Render Company Admin & Department Manager Dashboard."""
    return render_template("admin/dashboard.html")


@portal_bp.get("/platform")
@page_roles_required("Platform Admin Console", ROLE_SUPER_ADMIN)
def platform_admin():
    """Render Platform Super Administrator Console."""
    return render_template("admin/platform.html")
