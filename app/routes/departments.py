"""Department and agent management routes (SRS FR-1.6, FR-4.1 to FR-4.5)."""

from flask import Blueprint, request, session
from app.repositories.user_repository import UserRepository
from app.routes.helpers import err, ok
from app.security.audit import record_audit_event
from app.security.rbac import (
    ROLE_COMPANY_ADMIN,
    ROLE_DEPARTMENT_MANAGER,
    ROLE_SUPPORT_AGENT,
    roles_required,
)
from app.security.tenant import get_current_company_id

departments_bp = Blueprint("departments", __name__)
_user_repo = UserRepository()


@departments_bp.get("/")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER, ROLE_SUPPORT_AGENT)
def list_departments():
    return ok(_user_repo.list_departments(get_current_company_id()))


@departments_bp.post("/")
@roles_required(ROLE_COMPANY_ADMIN)
def create_department():
    company_id = get_current_company_id()
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    description = (payload.get("description") or "").strip()
    if len(name) < 2:
        return err("VALIDATION_ERROR", "Department name must be at least 2 characters.", 400)
    dept = _user_repo.create_department(company_id, name, description)
    record_audit_event(company_id, session["user_id"], "department.created", "Departments", dept["id"] if dept else None)
    return ok(dept, status=201)


@departments_bp.get("/members")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER, ROLE_SUPPORT_AGENT)
def list_all_members():
    dept_id = request.args.get("department_id", type=int)
    return ok(_user_repo.list_department_members(get_current_company_id(), department_id=dept_id))


@departments_bp.post("/<int:dept_id>/members")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER)
def add_department_member(dept_id: int):
    company_id = get_current_company_id()
    if not _user_repo.get_department_by_id(company_id, dept_id):
        return err("NOT_FOUND", "Department not found.", 404)
    payload = request.get_json(silent=True) or {}
    user_id = payload.get("user_id")
    member_role = payload.get("member_role", "agent")
    if not user_id or member_role not in ("agent", "manager"):
        return err("VALIDATION_ERROR", "Valid user_id and member_role ('agent' or 'manager') are required.", 400)

    user = _user_repo.get_by_id(int(user_id))
    if not user or int(user.get("company_id") or 0) != int(company_id) or user["role"] == "customer":
        return err("NOT_FOUND", "Staff member not found in this company.", 404)

    member = _user_repo.add_department_member(company_id, dept_id, int(user_id), member_role)
    record_audit_event(company_id, session["user_id"], "department.member_added", "DepartmentMembers", dept_id, {"user_id": user_id})
    return ok(member, status=201)


@departments_bp.get("/workload")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER, ROLE_SUPPORT_AGENT)
def get_agent_workload():
    return ok(_user_repo.get_agent_workloads(get_current_company_id()))
