"""Authentication, tenant onboarding, and employee management routes (SRS FR-1.1, FR-1.4 to FR-1.6)."""

import re
from flask import Blueprint, request, session
from app.repositories.company_repository import CompanyRepository
from app.repositories.user_repository import UserRepository
from app.routes.helpers import err, ok
from app.security.audit import record_audit_event
from app.security.auth import hash_password, login_required, verify_password
from app.security.rbac import (
    ROLE_COMPANY_ADMIN,
    ROLE_CUSTOMER,
    ROLE_DEPARTMENT_MANAGER,
    ROLE_SUPER_ADMIN,
    ROLE_SUPPORT_AGENT,
    roles_required,
)
from app.security.tenant import get_current_company_id

auth_bp = Blueprint("auth", __name__)
_company_repo = CompanyRepository()
_user_repo = UserRepository()

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
STAFF_ROLES = {ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER, ROLE_SUPPORT_AGENT}


def _set_user_session(user: dict, tenant_code: str | None = None) -> None:
    session.clear()
    session["user_id"] = user["id"]
    session["company_id"] = user.get("company_id")
    session["role"] = user["role"]
    session["full_name"] = user["full_name"]
    session["email"] = user["email"]
    session["tenant_code"] = tenant_code


@auth_bp.post("/register-company")
def register_company():
    """Register a new tenant company and initial Company Admin."""
    payload = request.get_json(silent=True) or {}
    tenant_code = (payload.get("tenant_code") or "").strip().upper()
    company_name = (payload.get("company_name") or "").strip()
    full_name = (payload.get("full_name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    if not re.fullmatch(r"[A-Z0-9_-]{2,20}", tenant_code):
        return err("VALIDATION_ERROR", "Tenant code must be 2-20 alphanumeric characters.", 400)
    if len(company_name) < 2 or len(full_name) < 2 or not EMAIL_RE.match(email) or len(password) < 8:
        return err("VALIDATION_ERROR", "Valid company name, admin name, email, and 8+ char password are required.", 400)
    if _company_repo.get_by_tenant_code(tenant_code):
        return err("CONFLICT", f"Tenant code '{tenant_code}' is already registered.", 409)

    company = _company_repo.create_company(tenant_code=tenant_code, name=company_name)
    admin_user = _user_repo.create_user(
        company_id=company["id"],
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=ROLE_COMPANY_ADMIN,
    )
    _set_user_session(admin_user, tenant_code=company["tenant_code"])
    record_audit_event(company["id"], admin_user["id"], "company.registered", "Companies", company["id"])
    return ok({"company": company, "user": admin_user}, status=201)


@auth_bp.post("/register")
def register_customer():
    """Customer self-registration within a specific tenant workspace."""
    payload = request.get_json(silent=True) or {}
    tenant_code = (payload.get("tenant_code") or "").strip().upper()
    full_name = (payload.get("full_name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    company = _company_repo.get_by_tenant_code(tenant_code)
    if not company or company["status"] != "active":
        return err("NOT_FOUND", "Active company workspace not found for that tenant code.", 404)
    if len(full_name) < 2 or not EMAIL_RE.match(email) or len(password) < 8:
        return err("VALIDATION_ERROR", "Valid full name, email, and 8+ char password are required.", 400)
    if _user_repo.get_auth_user_by_email_and_company(email, company["id"]):
        return err("CONFLICT", "An account with this email already exists in this company.", 409)

    user = _user_repo.create_user(
        company_id=company["id"],
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=ROLE_CUSTOMER,
    )
    _set_user_session(user, tenant_code=company["tenant_code"])
    record_audit_event(company["id"], user["id"], "customer.registered", "Users", user["id"])
    return ok({"user": user, "company": {"id": company["id"], "tenant_code": company["tenant_code"], "name": company["name"]}}, status=201)


@auth_bp.post("/login")
def login():
    """Authenticate a user and establish a server-side session."""
    payload = request.get_json(silent=True) or {}
    tenant_code = (payload.get("tenant_code") or "").strip().upper()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    if not EMAIL_RE.match(email) or not password:
        return err("VALIDATION_ERROR", "Email and password are required.", 400)

    company = None
    if tenant_code:
        company = _company_repo.get_by_tenant_code(tenant_code)
        if not company:
            return err("UNAUTHORIZED", "Invalid credentials or tenant code.", 401)
        if company["status"] != "active":
            return err("FORBIDDEN", "This company account is currently suspended.", 403)
        user = _user_repo.get_auth_user_by_email_and_company(email, company["id"])
    else:
        user = _user_repo.get_auth_user_by_email_and_company(email, None)

    if not user or not user["is_active"] or not verify_password(user["password_hash"], password):
        return err("UNAUTHORIZED", "Invalid email or password.", 401)

    _set_user_session(user, tenant_code=(company["tenant_code"] if company else "PLATFORM"))
    record_audit_event(user.get("company_id"), user["id"], "user.login", "Users", user["id"])
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return ok({"user": safe_user, "tenant_code": session.get("tenant_code")})


@auth_bp.post("/logout")
@login_required
def logout():
    """Clear the authenticated user session."""
    session.clear()
    return ok({"logged_out": True})


@auth_bp.get("/me")
def current_user():
    """Return current session identity or null if not logged in."""
    if "user_id" not in session:
        return ok(None)
    return ok({
        "user_id": session.get("user_id"),
        "company_id": session.get("company_id"),
        "role": session.get("role"),
        "full_name": session.get("full_name"),
        "email": session.get("email"),
        "tenant_code": session.get("tenant_code"),
    })


@auth_bp.get("/employees")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER, ROLE_SUPPORT_AGENT)
def list_employees():
    """List users in the current tenant company."""
    company_id = get_current_company_id()
    role = request.args.get("role")
    return ok(_user_repo.list_company_users(company_id, role=role))


@auth_bp.post("/employees")
@roles_required(ROLE_COMPANY_ADMIN)
def create_employee():
    """Create/invite an internal employee (support_agent, department_manager, or company_admin)."""
    company_id = get_current_company_id()
    payload = request.get_json(silent=True) or {}
    full_name = (payload.get("full_name") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    role = payload.get("role") or ROLE_SUPPORT_AGENT

    if role not in STAFF_ROLES:
        return err("VALIDATION_ERROR", f"Invalid staff role. Must be one of {sorted(STAFF_ROLES)}.", 400)
    if len(full_name) < 2 or not EMAIL_RE.match(email) or len(password) < 8:
        return err("VALIDATION_ERROR", "Valid full name, email, and 8+ char password are required.", 400)
    if _user_repo.get_auth_user_by_email_and_company(email, company_id):
        return err("CONFLICT", "User email already exists in this company.", 409)

    user = _user_repo.create_user(company_id, full_name, email, hash_password(password), role)
    record_audit_event(company_id, session["user_id"], "employee.created", "Users", user["id"], {"role": role})
    return ok(user, status=201)


@auth_bp.patch("/employees/<int:user_id>")
@roles_required(ROLE_COMPANY_ADMIN)
def toggle_employee(user_id: int):
    """Activate or deactivate an employee within the current company."""
    company_id = get_current_company_id()
    payload = request.get_json(silent=True) or {}
    if "is_active" not in payload:
        return err("VALIDATION_ERROR", "is_active boolean is required.", 400)
    updated = _user_repo.update_user_active(company_id, user_id, bool(payload["is_active"]))
    if not updated:
        return err("NOT_FOUND", "User not found in your company.", 404)
    record_audit_event(company_id, session["user_id"], "employee.status_changed", "Users", user_id, {"is_active": updated["is_active"]})
    return ok(updated)
