"""Repository for Users, Departments, DepartmentMembers, and agent workload tracking."""

from typing import Any
from app.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository):
    """Data access for user authentication, RBAC accounts, and department teams."""

    def get_by_id(self, user_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            "SELECT id, company_id, full_name, email, role, is_active, created_at FROM Users WHERE id = %s",
            (user_id,),
        )

    def get_auth_user_by_email_and_company(self, email: str, company_id: int | None) -> dict[str, Any] | None:
        if company_id is None:
            return self.fetch_one(
                "SELECT * FROM Users WHERE LOWER(email) = LOWER(%s) AND company_id IS NULL",
                (email.strip(),),
            )
        return self.fetch_one(
            "SELECT * FROM Users WHERE LOWER(email) = LOWER(%s) AND company_id = %s",
            (email.strip(), company_id),
        )

    def create_user(
        self,
        company_id: int | None,
        full_name: str,
        email: str,
        password_hash: str,
        role: str,
    ) -> dict[str, Any]:
        row = self.insert_returning(
            "INSERT INTO Users (company_id, full_name, email, password_hash, role) "
            "VALUES (%s, %s, LOWER(%s), %s, %s) "
            "RETURNING id, company_id, full_name, email, role, is_active, created_at",
            (company_id, full_name.strip(), email.strip(), password_hash, role),
        )
        assert row is not None
        return row

    def list_company_users(self, company_id: int, role: str | None = None) -> list[dict[str, Any]]:
        if role:
            return self.fetch_all(
                "SELECT id, company_id, full_name, email, role, is_active, created_at "
                "FROM Users WHERE company_id = %s AND role = %s ORDER BY full_name ASC",
                (company_id, role),
            )
        return self.fetch_all(
            "SELECT id, company_id, full_name, email, role, is_active, created_at "
            "FROM Users WHERE company_id = %s ORDER BY role ASC, full_name ASC",
            (company_id,),
        )

    def update_user_active(self, company_id: int, user_id: int, is_active: bool) -> dict[str, Any] | None:
        return self.insert_returning(
            "UPDATE Users SET is_active = %s WHERE id = %s AND company_id = %s "
            "RETURNING id, full_name, email, role, is_active",
            (is_active, user_id, company_id),
        )

    def list_departments(self, company_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT d.id, d.company_id, d.name, d.description, d.created_at, "
            "COUNT(DISTINCT dm.user_id) AS member_count "
            "FROM Departments d "
            "LEFT JOIN DepartmentMembers dm ON dm.department_id = d.id AND dm.company_id = d.company_id "
            "WHERE d.company_id = %s GROUP BY d.id ORDER BY d.name ASC"
        )
        return self.fetch_all(sql, (company_id,))

    def get_department_by_id(self, company_id: int, department_id: int) -> dict[str, Any] | None:
        return self.fetch_one(
            "SELECT * FROM Departments WHERE id = %s AND company_id = %s",
            (department_id, company_id),
        )

    def create_department(self, company_id: int, name: str, description: str = "") -> dict[str, Any] | None:
        return self.insert_returning(
            "INSERT INTO Departments (company_id, name, description) VALUES (%s, %s, %s) RETURNING *",
            (company_id, name.strip(), description.strip()),
        )

    def add_department_member(
        self,
        company_id: int,
        department_id: int,
        user_id: int,
        member_role: str = "agent",
    ) -> dict[str, Any] | None:
        sql = (
            "INSERT INTO DepartmentMembers (company_id, department_id, user_id, member_role) "
            "VALUES (%s, %s, %s, %s) "
            "ON CONFLICT (department_id, user_id) DO UPDATE SET member_role = EXCLUDED.member_role RETURNING *"
        )
        return self.insert_returning(sql, (company_id, department_id, user_id, member_role))

    def list_department_members(self, company_id: int, department_id: int | None = None) -> list[dict[str, Any]]:
        if department_id is not None:
            sql = (
                "SELECT dm.id, dm.department_id, dm.user_id, dm.member_role, u.full_name, u.email, u.role, u.is_active "
                "FROM DepartmentMembers dm JOIN Users u ON u.id = dm.user_id "
                "WHERE dm.company_id = %s AND dm.department_id = %s ORDER BY u.full_name ASC"
            )
            return self.fetch_all(sql, (company_id, department_id))
        sql = (
            "SELECT dm.id, dm.department_id, d.name AS department_name, dm.user_id, dm.member_role, "
            "u.full_name, u.email, u.role, u.is_active "
            "FROM DepartmentMembers dm "
            "JOIN Departments d ON d.id = dm.department_id "
            "JOIN Users u ON u.id = dm.user_id "
            "WHERE dm.company_id = %s ORDER BY d.name ASC, u.full_name ASC"
        )
        return self.fetch_all(sql, (company_id,))

    def get_agent_workloads(self, company_id: int) -> list[dict[str, Any]]:
        """Return active agents/managers per department along with current open ticket counts (FR-4.4)."""
        sql = (
            "SELECT dm.department_id, d.name AS department_name, u.id AS agent_id, u.full_name, u.email, "
            "u.is_active, COUNT(t.id) AS open_ticket_count "
            "FROM DepartmentMembers dm "
            "JOIN Departments d ON d.id = dm.department_id "
            "JOIN Users u ON u.id = dm.user_id "
            "LEFT JOIN Tickets t ON t.assigned_agent_id = u.id "
            "  AND t.company_id = dm.company_id "
            "  AND t.status NOT IN ('Resolved', 'Closed') "
            "WHERE dm.company_id = %s AND u.is_active = TRUE "
            "GROUP BY dm.department_id, d.name, u.id, u.full_name, u.email, u.is_active "
            "ORDER BY open_ticket_count ASC, u.full_name ASC"
        )
        return self.fetch_all(sql, (company_id,))

    def get_department_notification_recipients(self, company_id: int, department_id: int | None) -> list[str]:
        """Return active manager/agent emails in a department (or company admins as fallback)."""
        if department_id is not None:
            rows = self.fetch_all(
                "SELECT DISTINCT u.email FROM DepartmentMembers dm "
                "JOIN Users u ON u.id = dm.user_id "
                "WHERE dm.company_id = %s AND dm.department_id = %s AND u.is_active = TRUE",
                (company_id, department_id),
            )
            if rows:
                return [r["email"] for r in rows]
        admins = self.fetch_all(
            "SELECT email FROM Users WHERE company_id = %s AND role IN ('company_admin', 'department_manager') AND is_active = TRUE",
            (company_id,),
        )
        return [r["email"] for r in admins]
