"""Analytics and CSV export routes (SRS FR-9.1 to FR-9.6)."""

from flask import Blueprint, Response
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.ticket_repository import TicketRepository
from app.routes.helpers import ok
from app.security.rbac import ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER, roles_required
from app.security.tenant import get_current_company_id
from app.services.analytics_service import export_rows_to_csv

analytics_bp = Blueprint("analytics", __name__)
_analytics_repo = AnalyticsRepository()
_ticket_repo = TicketRepository()


@analytics_bp.get("/dashboard")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER)
def dashboard_metrics():
    """Return real-time ticket, SLA, workload, and satisfaction metrics computed from PostgreSQL."""
    company_id = get_current_company_id()
    return ok({
        "summary": _analytics_repo.get_summary(company_id),
        "departments": _analytics_repo.get_department_breakdown(company_id),
        "agents": _analytics_repo.get_agent_performance(company_id),
        "categories": _analytics_repo.get_category_distribution(company_id),
        "priorities": _analytics_repo.get_priority_distribution(company_id),
    })


@analytics_bp.get("/export.csv")
@roles_required(ROLE_COMPANY_ADMIN, ROLE_DEPARTMENT_MANAGER)
def export_tickets_csv():
    """Export tenant ticket records as CSV (FR-9.6)."""
    company_id = get_current_company_id()
    rows = _ticket_repo.list_tickets(company_id)
    fieldnames = [
        "ticket_code",
        "subject",
        "category",
        "priority",
        "status",
        "department_name",
        "assigned_agent_name",
        "customer_name",
        "created_at",
        "resolved_at",
    ]
    csv_body = export_rows_to_csv(rows, fieldnames)
    return Response(
        csv_body,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=querysense_tickets_report.csv"},
    )
