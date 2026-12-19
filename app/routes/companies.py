"""Company management, workflow policies, and platform super-admin routes (SRS FR-1.2, FR-1.3, FR-1.9, FR-3.7, FR-4.2, FR-6.1)."""

from flask import Blueprint, request, session
from app.models.enums import PRIORITY_LEVELS
from app.repositories.company_repository import CompanyRepository
from app.repositories.user_repository import UserRepository
from app.routes.helpers import err, ok
from app.security.audit import record_audit_event
from app.security.rbac import ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER, ROLE_SUPER_ADMIN, roles_required
from app.security.tenant import get_current_company_id

companies_bp = Blueprint("companies", __name__)
_company_repo = CompanyRepository()
_user_repo = UserRepository()


@companies_bp.get("/current")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER)
def get_current_company():
    company_id = get_current_company_id()
    return ok(_company_repo.get_by_id(company_id))


@companies_bp.patch("/current")
@roles_required(ROLE_COMPANY_ADMIN)
def update_current_company():
    company_id = get_current_company_id()
    current = _company_repo.get_by_id(company_id)
    if not current:
        return err("NOT_FOUND", "Company not found.", 404)
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or current["name"]).strip()
    allow_reopen = bool(payload["allow_reopen"]) if "allow_reopen" in payload else current["allow_reopen"]
    branding_json = payload.get("branding_json", current.get("branding_json"))
    updated = _company_repo.update_company_profile(company_id, name, allow_reopen, branding_json)
    record_audit_event(company_id, session["user_id"], "company.updated", "Companies", company_id)
    return ok(updated)


@companies_bp.get("/sla-policies")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER)
def get_sla_policies():
    return ok(_company_repo.get_sla_policies(get_current_company_id()))


@companies_bp.put("/sla-policies")
@roles_required(ROLE_COMPANY_ADMIN)
def upsert_sla_policy():
    company_id = get_current_company_id()
    payload = request.get_json(silent=True) or {}
    priority = payload.get("priority")
    if priority not in PRIORITY_LEVELS:
        return err("VALIDATION_ERROR", f"Priority must be one of {PRIORITY_LEVELS}.", 400)
    try:
        resp_min = int(payload["first_response_minutes"])
        res_min = int(payload["resolution_minutes"])
    except (KeyError, TypeError, ValueError):
        return err("VALIDATION_ERROR", "Valid integer minutes are required.", 400)
    if resp_min <= 0 or res_min <= 0:
        return err("VALIDATION_ERROR", "Minutes must be positive.", 400)
    policy = _company_repo.upsert_sla_policy(company_id, priority, resp_min, res_min)
    record_audit_event(company_id, session["user_id"], "sla_policy.updated", "SLAPolicies", priority)
    return ok(policy)


@companies_bp.get("/priority-rules")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER)
def get_priority_rules():
    return ok(_company_repo.get_priority_rules(get_current_company_id()))


@companies_bp.post("/priority-rules")
@roles_required(ROLE_COMPANY_ADMIN)
def upsert_priority_rule():
    company_id = get_current_company_id()
    payload = request.get_json(silent=True) or {}
    rule_name = (payload.get("rule_name") or "").strip()
    keywords_csv = (payload.get("keywords_csv") or "").strip()
    suggested_priority = payload.get("suggested_priority")
    if not rule_name or not keywords_csv or suggested_priority not in PRIORITY_LEVELS:
        return err("VALIDATION_ERROR", "rule_name, keywords_csv, and valid suggested_priority are required.", 400)
    rule = _company_repo.upsert_priority_rule(
        company_id, rule_name, keywords_csv, suggested_priority, int(payload.get("sort_order", 100))
    )
    record_audit_event(company_id, session["user_id"], "priority_rule.updated", "PriorityRules", rule_name)
    return ok(rule, status=201)


@companies_bp.get("/category-mappings")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER)
def get_category_mappings():
    return ok(_company_repo.get_category_mappings(get_current_company_id()))


@companies_bp.post("/category-mappings")
@roles_required(ROLE_COMPANY_ADMIN)
def upsert_category_mapping():
    company_id = get_current_company_id()
    payload = request.get_json(silent=True) or {}
    category = (payload.get("category") or "").strip()
    dept_id = payload.get("department_id")
    if not category or not dept_id:
        return err("VALIDATION_ERROR", "category and department_id are required.", 400)
    if not _user_repo.get_department_by_id(company_id, int(dept_id)):
        return err("NOT_FOUND", "Department not found in your company.", 404)
    mapping = _company_repo.upsert_category_mapping(company_id, category, int(dept_id))
    record_audit_event(company_id, session["user_id"], "category_mapping.updated", "CategoryDepartmentMappings", category)
    return ok(mapping, status=201)


@companies_bp.get("/platform")
@roles_required(ROLE_SUPER_ADMIN)
def list_platform_companies():
    """Super Admin view of companies without complaint contents (FR-1.9)."""
    return ok(_company_repo.list_all_for_platform())


@companies_bp.patch("/platform/<int:company_id>/status")
@roles_required(ROLE_SUPER_ADMIN)
def update_company_status(company_id: int):
    """Activate or suspend a company account without accessing complaint data."""
    payload = request.get_json(silent=True) or {}
    status = payload.get("status")
    if status not in ("active", "suspended"):
        return err("VALIDATION_ERROR", "Status must be 'active' or 'suspended'.", 400)
    updated = _company_repo.update_company_status(company_id, status)
    if not updated:
        return err("NOT_FOUND", "Company not found.", 404)
    record_audit_event(company_id, session["user_id"], "company.status_changed", "Companies", company_id, {"status": status})
    return ok(updated)
