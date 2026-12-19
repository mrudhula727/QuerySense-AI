"""Repository computing real-time analytics from PostgreSQL records (SRS FR-9.1 to FR-9.5)."""

from typing import Any
from app.repositories.base_repository import BaseRepository


class AnalyticsRepository(BaseRepository):
    """Tenant-scoped SQL aggregations for dashboards and reports."""

    def get_summary(self, company_id: int) -> dict[str, Any]:
        sql = (
            "SELECT "
            "COUNT(*) AS total_tickets, "
            "COUNT(*) FILTER (WHERE status NOT IN ('Resolved', 'Closed')) AS open_tickets, "
            "COUNT(*) FILTER (WHERE status IN ('Resolved', 'Closed')) AS resolved_tickets, "
            "COUNT(*) FILTER (WHERE status = 'Escalated' OR (status NOT IN ('Resolved', 'Closed', 'Waiting for Customer') AND resolution_due_at < NOW())) AS overdue_tickets, "
            "ROUND(AVG(EXTRACT(EPOCH FROM (first_responded_at - created_at)) / 60.0) FILTER (WHERE first_responded_at IS NOT NULL), 2) AS avg_first_response_minutes, "
            "ROUND(AVG(EXTRACT(EPOCH FROM (resolved_at - created_at)) / 60.0) FILTER (WHERE resolved_at IS NOT NULL), 2) AS avg_resolution_minutes, "
            "ROUND(100.0 * COUNT(*) FILTER (WHERE resolved_at IS NOT NULL AND (resolution_due_at IS NULL OR resolved_at <= resolution_due_at)) / NULLIF(COUNT(*) FILTER (WHERE resolved_at IS NOT NULL), 0), 2) AS sla_compliance_pct "
            "FROM Tickets WHERE company_id = %s"
        )
        summary = self.fetch_one(sql, (company_id,)) or {}
        csat = self.fetch_one(
            "SELECT COUNT(*) AS feedback_count, ROUND(AVG(rating), 2) AS avg_csat FROM Feedback WHERE company_id = %s",
            (company_id,),
        ) or {}
        return {**summary, **csat}

    def get_department_breakdown(self, company_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT COALESCE(d.name, 'Unassigned') AS department_name, "
            "COUNT(t.id) AS total_tickets, "
            "COUNT(t.id) FILTER (WHERE t.status NOT IN ('Resolved', 'Closed')) AS open_tickets, "
            "COUNT(t.id) FILTER (WHERE t.status IN ('Resolved', 'Closed')) AS resolved_tickets "
            "FROM Tickets t LEFT JOIN Departments d ON d.id = t.department_id "
            "WHERE t.company_id = %s GROUP BY COALESCE(d.name, 'Unassigned') ORDER BY total_tickets DESC"
        )
        return self.fetch_all(sql, (company_id,))

    def get_agent_performance(self, company_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT COALESCE(u.full_name, 'Unassigned') AS agent_name, "
            "COUNT(t.id) AS total_assigned, "
            "COUNT(t.id) FILTER (WHERE t.status NOT IN ('Resolved', 'Closed')) AS active_tickets, "
            "COUNT(t.id) FILTER (WHERE t.status IN ('Resolved', 'Closed')) AS resolved_tickets "
            "FROM Tickets t LEFT JOIN Users u ON u.id = t.assigned_agent_id "
            "WHERE t.company_id = %s GROUP BY COALESCE(u.full_name, 'Unassigned') ORDER BY total_assigned DESC"
        )
        return self.fetch_all(sql, (company_id,))

    def get_category_distribution(self, company_id: int) -> list[dict[str, Any]]:
        return self.fetch_all(
            "SELECT COALESCE(category, 'Uncategorized') AS category, COUNT(*) AS ticket_count "
            "FROM Tickets WHERE company_id = %s GROUP BY COALESCE(category, 'Uncategorized') ORDER BY ticket_count DESC",
            (company_id,),
        )

    def get_priority_distribution(self, company_id: int) -> list[dict[str, Any]]:
        return self.fetch_all(
            "SELECT priority, COUNT(*) AS ticket_count FROM Tickets WHERE company_id = %s GROUP BY priority ORDER BY ticket_count DESC",
            (company_id,),
        )
