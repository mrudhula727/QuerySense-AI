"""Tenant-scoped repository for Tickets, TicketHistory, TicketResponses, Attachments, Predictions, Feedback, and Escalations."""

from datetime import datetime
from typing import Any
from app.repositories.base_repository import BaseRepository


class TicketRepository(BaseRepository):
    """Data access layer for company-isolated ticket records (SRS FR-1.8, DR-1, DR-3)."""

    def create_ticket(
        self,
        company_id: int,
        ticket_code: str,
        customer_id: int,
        department_id: int | None,
        assigned_agent_id: int | None,
        subject: str,
        description: str,
        category: str | None,
        priority: str,
        status: str,
        first_response_due_at: datetime | None,
        resolution_due_at: datetime | None,
    ) -> dict[str, Any]:
        sql = (
            "INSERT INTO Tickets ("
            "company_id, ticket_code, customer_id, department_id, assigned_agent_id, "
            "subject, description, category, priority, status, is_ai_verified, "
            "first_response_due_at, resolution_due_at"
            ") VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE, %s, %s) RETURNING *"
        )
        row = self.insert_returning(
            sql,
            (
                company_id,
                ticket_code,
                customer_id,
                department_id,
                assigned_agent_id,
                subject.strip(),
                description.strip(),
                category,
                priority,
                status,
                first_response_due_at,
                resolution_due_at,
            ),
        )
        assert row is not None
        return row

    def list_tickets(
        self,
        company_id: int,
        customer_id: int | None = None,
        assigned_agent_id: int | None = None,
        unassigned_only: bool = False,
        status: str | None = None,
        department_id: int | None = None,
    ) -> list[dict[str, Any]]:
        clauses = ["t.company_id = %s"]
        params: list[Any] = [company_id]

        if customer_id is not None:
            clauses.append("t.customer_id = %s")
            params.append(customer_id)
        if assigned_agent_id is not None:
            clauses.append("t.assigned_agent_id = %s")
            params.append(assigned_agent_id)
        if unassigned_only:
            clauses.append("t.assigned_agent_id IS NULL")
        if status:
            clauses.append("t.status = %s")
            params.append(status)
        if department_id is not None:
            clauses.append("t.department_id = %s")
            params.append(department_id)

        sql = (
            "SELECT t.id, t.ticket_code, t.company_id, t.customer_id, cu.full_name AS customer_name, cu.email AS customer_email, "
            "t.department_id, d.name AS department_name, t.assigned_agent_id, ag.full_name AS assigned_agent_name, "
            "t.subject, t.category, t.priority, t.status, t.is_ai_verified, "
            "t.first_response_due_at, t.resolution_due_at, t.resolved_at, t.created_at, t.updated_at "
            "FROM Tickets t "
            "JOIN Users cu ON cu.id = t.customer_id "
            "LEFT JOIN Departments d ON d.id = t.department_id "
            "LEFT JOIN Users ag ON ag.id = t.assigned_agent_id "
            f"WHERE {' AND '.join(clauses)} ORDER BY t.created_at DESC"
        )
        return self.fetch_all(sql, tuple(params))

    def get_by_id(self, company_id: int, ticket_id: int) -> dict[str, Any] | None:
        sql = (
            "SELECT t.*, cu.full_name AS customer_name, cu.email AS customer_email, "
            "d.name AS department_name, ag.full_name AS assigned_agent_name, ag.email AS assigned_agent_email "
            "FROM Tickets t "
            "JOIN Users cu ON cu.id = t.customer_id "
            "LEFT JOIN Departments d ON d.id = t.department_id "
            "LEFT JOIN Users ag ON ag.id = t.assigned_agent_id "
            "WHERE t.id = %s AND t.company_id = %s"
        )
        return self.fetch_one(sql, (ticket_id, company_id))

    def list_historical_for_similarity(
        self,
        company_id: int,
        exclude_ticket_id: int | None = None,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        if exclude_ticket_id is not None:
            sql = (
                "SELECT id, company_id, ticket_code, subject, description, status "
                "FROM Tickets WHERE company_id = %s AND id <> %s ORDER BY created_at DESC LIMIT %s"
            )
            return self.fetch_all(sql, (company_id, exclude_ticket_id, limit))
        sql = (
            "SELECT id, company_id, ticket_code, subject, description, status "
            "FROM Tickets WHERE company_id = %s ORDER BY created_at DESC LIMIT %s"
        )
        return self.fetch_all(sql, (company_id, limit))

    def update_ticket_fields(self, company_id: int, ticket_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        if not updates:
            return self.get_by_id(company_id, ticket_id)
        allowed = {
            "department_id",
            "assigned_agent_id",
            "category",
            "priority",
            "status",
            "is_ai_verified",
            "resolution_summary",
            "first_responded_at",
            "resolved_at",
            "reopen_count",
        }
        filtered = {k: v for k, v in updates.items() if k in allowed}
        if not filtered:
            return self.get_by_id(company_id, ticket_id)

        set_clause = ", ".join(f"{col} = %s" for col in filtered)
        params = list(filtered.values()) + [ticket_id, company_id]
        sql = f"UPDATE Tickets SET {set_clause} WHERE id = %s AND company_id = %s RETURNING *"
        return self.insert_returning(sql, tuple(params))

    def add_history(
        self,
        company_id: int,
        ticket_id: int,
        changed_by_user_id: int | None,
        field_name: str,
        old_value: Any,
        new_value: Any,
    ) -> None:
        sql = (
            "INSERT INTO TicketHistory (company_id, ticket_id, changed_by_user_id, field_name, old_value, new_value) "
            "VALUES (%s, %s, %s, %s, %s, %s)"
        )
        self.execute(
            sql,
            (
                company_id,
                ticket_id,
                changed_by_user_id,
                field_name,
                str(old_value) if old_value is not None else None,
                str(new_value) if new_value is not None else None,
            ),
        )

    def get_history(self, company_id: int, ticket_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT h.*, u.full_name AS changed_by_name "
            "FROM TicketHistory h LEFT JOIN Users u ON u.id = h.changed_by_user_id "
            "WHERE h.company_id = %s AND h.ticket_id = %s ORDER BY h.created_at ASC, h.id ASC"
        )
        return self.fetch_all(sql, (company_id, ticket_id))

    def add_response(
        self,
        company_id: int,
        ticket_id: int,
        author_user_id: int,
        body: str,
        is_internal_note: bool = False,
    ) -> dict[str, Any] | None:
        sql = (
            "INSERT INTO TicketResponses (company_id, ticket_id, author_user_id, body, is_internal_note) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING *"
        )
        return self.insert_returning(sql, (company_id, ticket_id, author_user_id, body.strip(), is_internal_note))

    def get_responses(self, company_id: int, ticket_id: int, include_internal: bool = False) -> list[dict[str, Any]]:
        if include_internal:
            sql = (
                "SELECT r.*, u.full_name AS author_name, u.role AS author_role "
                "FROM TicketResponses r JOIN Users u ON u.id = r.author_user_id "
                "WHERE r.company_id = %s AND r.ticket_id = %s ORDER BY r.created_at ASC, r.id ASC"
            )
            return self.fetch_all(sql, (company_id, ticket_id))
        sql = (
            "SELECT r.*, u.full_name AS author_name, u.role AS author_role "
            "FROM TicketResponses r JOIN Users u ON u.id = r.author_user_id "
            "WHERE r.company_id = %s AND r.ticket_id = %s AND r.is_internal_note = FALSE "
            "ORDER BY r.created_at ASC, r.id ASC"
        )
        return self.fetch_all(sql, (company_id, ticket_id))

    def add_attachment(
        self,
        company_id: int,
        ticket_id: int,
        uploaded_by_user_id: int,
        original_filename: str,
        stored_filename: str,
        content_type: str | None,
        size_bytes: int,
    ) -> dict[str, Any] | None:
        sql = (
            "INSERT INTO TicketAttachments ("
            "company_id, ticket_id, uploaded_by_user_id, original_filename, stored_filename, content_type, size_bytes"
            ") VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING *"
        )
        return self.insert_returning(
            sql,
            (company_id, ticket_id, uploaded_by_user_id, original_filename, stored_filename, content_type, size_bytes),
        )

    def get_attachments(self, company_id: int, ticket_id: int) -> list[dict[str, Any]]:
        return self.fetch_all(
            "SELECT id, company_id, ticket_id, uploaded_by_user_id, original_filename, content_type, size_bytes, created_at "
            "FROM TicketAttachments WHERE company_id = %s AND ticket_id = %s ORDER BY created_at ASC",
            (company_id, ticket_id),
        )

    def get_attachment_by_id(self, company_id: int, attachment_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            "SELECT * FROM TicketAttachments WHERE id = %s AND company_id = %s",
            (attachment_id, company_id),
        )

    def save_prediction(
        self,
        company_id: int,
        ticket_id: int,
        predicted_category: str | None,
        confidence: float | None,
        needs_manual_review: bool,
        suggested_priority: str | None,
        matched_priority_rule: str | None,
        suggested_department_id: int | None,
        model_version: str | None,
    ) -> dict[str, Any] | None:
        sql = (
            "INSERT INTO Predictions ("
            "company_id, ticket_id, predicted_category, confidence, needs_manual_review, "
            "suggested_priority, matched_priority_rule, suggested_department_id, model_version"
            ") VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (ticket_id) DO UPDATE SET "
            "predicted_category = EXCLUDED.predicted_category, confidence = EXCLUDED.confidence, "
            "needs_manual_review = EXCLUDED.needs_manual_review, suggested_priority = EXCLUDED.suggested_priority "
            "RETURNING *"
        )
        return self.insert_returning(
            sql,
            (
                company_id,
                ticket_id,
                predicted_category,
                confidence,
                needs_manual_review,
                suggested_priority,
                matched_priority_rule,
                suggested_department_id,
                model_version,
            ),
        )

    def get_prediction(self, company_id: int, ticket_id: int) -> dict[str, Any] | None:
        sql = (
            "SELECT p.*, d.name AS suggested_department_name, u.full_name AS reviewed_by_name "
            "FROM Predictions p "
            "LEFT JOIN Departments d ON d.id = p.suggested_department_id "
            "LEFT JOIN Users u ON u.id = p.reviewed_by_user_id "
            "WHERE p.company_id = %s AND p.ticket_id = %s"
        )
        return self.fetch_one(sql, (company_id, ticket_id))

    def record_prediction_review(
        self,
        company_id: int,
        ticket_id: int,
        corrected_category: str | None,
        corrected_priority: str | None,
        reviewed_by_user_id: int,
    ) -> dict[str, Any] | None:
        sql = (
            "UPDATE Predictions SET corrected_category = %s, corrected_priority = %s, "
            "reviewed_by_user_id = %s, reviewed_at = NOW() "
            "WHERE company_id = %s AND ticket_id = %s RETURNING *"
        )
        return self.insert_returning(sql, (corrected_category, corrected_priority, reviewed_by_user_id, company_id, ticket_id))

    def add_feedback(
        self,
        company_id: int,
        ticket_id: int,
        customer_id: int,
        rating: int,
        comments: str | None,
    ) -> dict[str, Any] | None:
        sql = (
            "INSERT INTO Feedback (company_id, ticket_id, customer_id, rating, comments) "
            "VALUES (%s, %s, %s, %s, %s) "
            "ON CONFLICT (ticket_id) DO UPDATE SET rating = EXCLUDED.rating, comments = EXCLUDED.comments "
            "RETURNING *"
        )
        return self.insert_returning(sql, (company_id, ticket_id, customer_id, rating, (comments or "").strip() or None))

    def get_feedback(self, company_id: int, ticket_id: int) -> dict[str, Any] | None:
        return self.fetch_one("SELECT * FROM Feedback WHERE company_id = %s AND ticket_id = %s", (company_id, ticket_id))

    def add_escalation(
        self,
        company_id: int,
        ticket_id: int,
        reason: str,
        escalated_to_user_id: int | None = None,
    ) -> dict[str, Any] | None:
        return self.insert_returning(
            "INSERT INTO Escalations (company_id, ticket_id, reason, escalated_to_user_id) "
            "VALUES (%s, %s, %s, %s) RETURNING *",
            (company_id, ticket_id, reason.strip(), escalated_to_user_id),
        )

    def get_escalations(self, company_id: int, ticket_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT e.*, u.full_name AS escalated_to_name "
            "FROM Escalations e LEFT JOIN Users u ON u.id = e.escalated_to_user_id "
            "WHERE e.company_id = %s AND e.ticket_id = %s ORDER BY e.created_at DESC"
        )
        return self.fetch_all(sql, (company_id, ticket_id))

    def find_overdue_active_tickets(self) -> list[dict[str, Any]]:
        """Find open tickets whose first-response or resolution SLA deadline has elapsed (FR-6.2)."""
        sql = (
            "SELECT t.*, c.name AS company_name "
            "FROM Tickets t JOIN Companies c ON c.id = t.company_id "
            "WHERE c.status = 'active' "
            "  AND t.status NOT IN ('Waiting for Customer', 'Resolved', 'Closed', 'Escalated') "
            "  AND ("
            "    (t.first_responded_at IS NULL AND t.first_response_due_at IS NOT NULL AND t.first_response_due_at < NOW()) "
            "    OR (t.resolution_due_at IS NOT NULL AND t.resolution_due_at < NOW())"
            "  )"
        )
        return self.fetch_all(sql, ())
