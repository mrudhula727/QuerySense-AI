"""Repository for Companies, SLAPolicies, PriorityRules, CategoryDepartmentMappings, and EmailTemplates."""

import json
from typing import Any
from app.repositories.base_repository import BaseRepository


class CompanyRepository(BaseRepository):
    """Data access for tenant companies and company-level workflow configurations."""

    def create_company(self, tenant_code: str, name: str) -> dict[str, Any]:
        """Register a new company tenant and initialize default SLA policies."""
        row = self.insert_returning(
            "INSERT INTO Companies (tenant_code, name) VALUES (%s, %s) RETURNING *",
            (tenant_code.upper().strip(), name.strip()),
        )
        assert row is not None
        defaults = [("Critical", 15, 120), ("High", 60, 480), ("Medium", 240, 1440), ("Low", 1440, 4320)]
        for pri, resp_min, res_min in defaults:
            self.execute(
                "INSERT INTO SLAPolicies (company_id, priority, first_response_minutes, resolution_minutes) "
                "VALUES (%s, %s, %s, %s) ON CONFLICT (company_id, priority) DO NOTHING",
                (row["id"], pri, resp_min, res_min),
            )
        return row

    def get_by_id(self, company_id: int) -> dict[str, Any] | None:
        return self.fetch_one("SELECT * FROM Companies WHERE id = %s", (company_id,))

    def get_by_tenant_code(self, tenant_code: str) -> dict[str, Any] | None:
        return self.fetch_one("SELECT * FROM Companies WHERE UPPER(tenant_code) = UPPER(%s)", (tenant_code.strip(),))

    def list_all_for_platform(self) -> list[dict[str, Any]]:
        """Return company account metadata and aggregate counts without private complaint text (FR-1.9)."""
        sql = (
            "SELECT c.id, c.tenant_code, c.name, c.status, c.allow_reopen, c.created_at, "
            "(SELECT COUNT(*) FROM Users u WHERE u.company_id = c.id) AS user_count, "
            "(SELECT COUNT(*) FROM Tickets t WHERE t.company_id = c.id) AS ticket_count "
            "FROM Companies c ORDER BY c.id ASC"
        )
        return self.fetch_all(sql, ())

    def update_company_profile(
        self,
        company_id: int,
        name: str,
        allow_reopen: bool,
        branding_json: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        return self.insert_returning(
            "UPDATE Companies SET name = %s, allow_reopen = %s, branding_json = %s::jsonb "
            "WHERE id = %s RETURNING *",
            (name.strip(), allow_reopen, json.dumps(branding_json) if branding_json is not None else None, company_id),
        )

    def update_company_status(self, company_id: int, status: str) -> dict[str, Any] | None:
        return self.insert_returning(
            "UPDATE Companies SET status = %s WHERE id = %s RETURNING id, tenant_code, name, status",
            (status, company_id),
        )

    def get_sla_policies(self, company_id: int) -> list[dict[str, Any]]:
        return self.fetch_all(
            "SELECT id, priority, first_response_minutes, resolution_minutes FROM SLAPolicies WHERE company_id = %s",
            (company_id,),
        )

    def get_sla_policy_for_priority(self, company_id: int, priority: str) -> dict[str, Any] | None:
        return self.fetch_one(
            "SELECT first_response_minutes, resolution_minutes FROM SLAPolicies WHERE company_id = %s AND priority = %s",
            (company_id, priority),
        )

    def upsert_sla_policy(self, company_id: int, priority: str, first_resp_min: int, res_min: int) -> dict[str, Any] | None:
        sql = (
            "INSERT INTO SLAPolicies (company_id, priority, first_response_minutes, resolution_minutes) "
            "VALUES (%s, %s, %s, %s) "
            "ON CONFLICT (company_id, priority) DO UPDATE "
            "SET first_response_minutes = EXCLUDED.first_response_minutes, "
            "resolution_minutes = EXCLUDED.resolution_minutes RETURNING *"
        )
        return self.insert_returning(sql, (company_id, priority, first_resp_min, res_min))

    def get_priority_rules(self, company_id: int) -> list[dict[str, Any]]:
        rows = self.fetch_all(
            "SELECT id, rule_name, keywords_csv, suggested_priority, sort_order, is_active "
            "FROM PriorityRules WHERE company_id = %s AND is_active = TRUE ORDER BY sort_order ASC, id ASC",
            (company_id,),
        )
        return [
            {
                "id": r["id"],
                "name": r["rule_name"],
                "keywords": [k.strip() for k in r["keywords_csv"].split(",") if k.strip()],
                "keywords_csv": r["keywords_csv"],
                "priority": r["suggested_priority"],
                "sort_order": r["sort_order"],
            }
            for r in rows
        ]

    def upsert_priority_rule(
        self,
        company_id: int,
        rule_name: str,
        keywords_csv: str,
        suggested_priority: str,
        sort_order: int = 100,
    ) -> dict[str, Any] | None:
        sql = (
            "INSERT INTO PriorityRules (company_id, rule_name, keywords_csv, suggested_priority, sort_order) "
            "VALUES (%s, %s, %s, %s, %s) "
            "ON CONFLICT (company_id, rule_name) DO UPDATE "
            "SET keywords_csv = EXCLUDED.keywords_csv, suggested_priority = EXCLUDED.suggested_priority, "
            "sort_order = EXCLUDED.sort_order, is_active = TRUE RETURNING *"
        )
        return self.insert_returning(sql, (company_id, rule_name.strip(), keywords_csv.strip(), suggested_priority, sort_order))

    def get_category_mappings(self, company_id: int) -> list[dict[str, Any]]:
        sql = (
            "SELECT m.id, m.category, m.department_id, d.name AS department_name "
            "FROM CategoryDepartmentMappings m "
            "JOIN Departments d ON d.id = m.department_id "
            "WHERE m.company_id = %s ORDER BY m.category ASC"
        )
        return self.fetch_all(sql, (company_id,))

    def upsert_category_mapping(self, company_id: int, category: str, department_id: int) -> dict[str, Any] | None:
        sql = (
            "INSERT INTO CategoryDepartmentMappings (company_id, category, department_id) "
            "VALUES (%s, %s, %s) "
            "ON CONFLICT (company_id, category) DO UPDATE SET department_id = EXCLUDED.department_id RETURNING *"
        )
        return self.insert_returning(sql, (company_id, category.strip(), department_id))
