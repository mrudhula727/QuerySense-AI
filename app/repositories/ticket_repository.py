"""Tenant-scoped repository for Tickets, TicketHistory, TicketResponses, and Predictions."""

from typing import Any
from app.repositories.base_repository import BaseRepository


class TicketRepository(BaseRepository):
    """Data access layer for company-isolated ticket records (SRS FR-1.8, DR-1, DR-3)."""

    def list_by_company(self, company_id: int, status: str | None = None) -> list[dict[str, Any]]:
        """List tickets strictly scoped to a single company."""
        if status:
            sql = (
                "SELECT id, ticket_code, company_id, customer_id, department_id, assigned_agent_id, "
                "subject, status, priority, category, created_at, updated_at "
                "FROM Tickets WHERE company_id = %s AND status = %s ORDER BY created_at DESC"
            )
            return self.fetch_all(sql, (company_id, status))

        sql = (
            "SELECT id, ticket_code, company_id, customer_id, department_id, assigned_agent_id, "
            "subject, status, priority, category, created_at, updated_at "
            "FROM Tickets WHERE company_id = %s ORDER BY created_at DESC"
        )
        return self.fetch_all(sql, (company_id,))

    def get_by_id(self, company_id: int, ticket_id: int) -> dict[str, Any] | None:
        """Fetch a single ticket enforcing tenant isolation in the SQL predicate."""
        sql = "SELECT * FROM Tickets WHERE id = %s AND company_id = %s"
        return self.fetch_one(sql, (ticket_id, company_id))
