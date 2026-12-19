"""Knowledge Base routes (SRS FR-3.12 to FR-3.14, FR-7.3)."""

from flask import Blueprint, request, session
from app.repositories.company_repository import CompanyRepository
from app.repositories.kb_repository import KBRepository
from app.routes.helpers import err, ok
from app.security.audit import record_audit_event
from app.security.rbac import ROLE_COMPANY_ADMIN, ROLE_CUSTOMER, roles_required
from app.security.tenant import get_current_company_id

kb_bp = Blueprint("kb", __name__)
_kb_repo = KBRepository()
_company_repo = CompanyRepository()


@kb_bp.get("/")
def list_kb_entries():
    """List public KB entries (or all company KB entries for authenticated staff)."""
    company_id = get_current_company_id()
    if not company_id:
        tenant_code = (request.args.get("tenant_code") or "").strip()
        if not tenant_code:
            return ok([])
        company = _company_repo.get_by_tenant_code(tenant_code)
        if not company:
            return ok([])
        company_id = company["id"]
        public_only = True
    else:
        public_only = session.get("role") == ROLE_CUSTOMER

    category = request.args.get("category")
    return ok(_kb_repo.list_entries(company_id, public_only=public_only, category=category))


@kb_bp.post("/")
@roles_required(ROLE_COMPANY_ADMIN)
def create_kb_entry():
    """Create a structured KB entry linked to a category."""
    company_id = get_current_company_id()
    payload = request.get_json(silent=True) or {}
    title = (payload.get("title") or "").strip()
    content = (payload.get("content") or "").strip()
    if len(title) < 3 or len(content) < 10:
        return err("VALIDATION_ERROR", "Title (3+ chars) and content (10+ chars) are required.", 400)

    entry = _kb_repo.create_entry(
        company_id=company_id,
        title=title,
        category=payload.get("category"),
        content=content,
        is_public=bool(payload.get("is_public", True)),
    )
    record_audit_event(company_id, session["user_id"], "kb.created", "KnowledgeBase", entry["id"] if entry else None)
    return ok(entry, status=201)


@kb_bp.patch("/<int:kb_id>")
@roles_required(ROLE_COMPANY_ADMIN)
def update_kb_entry(kb_id: int):
    company_id = get_current_company_id()
    existing = _kb_repo.get_by_id(company_id, kb_id)
    if not existing:
        return err("NOT_FOUND", "KB entry not found.", 404)
    payload = request.get_json(silent=True) or {}
    updated = _kb_repo.update_entry(
        company_id=company_id,
        kb_id=kb_id,
        title=payload.get("title", existing["title"]),
        category=payload.get("category", existing.get("category")),
        content=payload.get("content", existing["content"]),
        is_public=bool(payload["is_public"]) if "is_public" in payload else existing["is_public"],
    )
    record_audit_event(company_id, session["user_id"], "kb.updated", "KnowledgeBase", kb_id)
    return ok(updated)


@kb_bp.delete("/<int:kb_id>")
@roles_required(ROLE_COMPANY_ADMIN)
def delete_kb_entry(kb_id: int):
    company_id = get_current_company_id()
    deleted = _kb_repo.delete_entry(company_id, kb_id)
    if not deleted:
        return err("NOT_FOUND", "KB entry not found.", 404)
    record_audit_event(company_id, session["user_id"], "kb.deleted", "KnowledgeBase", kb_id)
    return ok({"deleted": True, "id": kb_id})
