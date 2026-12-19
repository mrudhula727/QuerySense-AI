"""Repository for KnowledgeBase entries (SRS FR-3.12 to FR-3.14, FR-7.3)."""

from typing import Any
from app.repositories.base_repository import BaseRepository


class KBRepository(BaseRepository):
    """Tenant-scoped CRUD and search for KnowledgeBase troubleshooting entries."""

    def list_entries(
        self,
        company_id: int,
        public_only: bool = False,
        category: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses = ["company_id = %s"]
        params: list[Any] = [company_id]
        if public_only:
            clauses.append("is_public = TRUE")
        if category:
            clauses.append("LOWER(category) = LOWER(%s)")
            params.append(category.strip())
        sql = f"SELECT * FROM KnowledgeBase WHERE {' AND '.join(clauses)} ORDER BY updated_at DESC, id DESC"
        return self.fetch_all(sql, tuple(params))

    def get_by_id(self, company_id: int, kb_id: int) -> dict[str, Any] | None:
        return self.fetch_one("SELECT * FROM KnowledgeBase WHERE id = %s AND company_id = %s", (kb_id, company_id))

    def create_entry(
        self,
        company_id: int,
        title: str,
        category: str | None,
        content: str,
        is_public: bool = False,
    ) -> dict[str, Any] | None:
        return self.insert_returning(
            "INSERT INTO KnowledgeBase (company_id, title, category, content, is_public) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING *",
            (company_id, title.strip(), (category or "").strip() or None, content.strip(), is_public),
        )

    def update_entry(
        self,
        company_id: int,
        kb_id: int,
        title: str,
        category: str | None,
        content: str,
        is_public: bool,
    ) -> dict[str, Any] | None:
        return self.insert_returning(
            "UPDATE KnowledgeBase SET title = %s, category = %s, content = %s, is_public = %s "
            "WHERE id = %s AND company_id = %s RETURNING *",
            (title.strip(), (category or "").strip() or None, content.strip(), is_public, kb_id, company_id),
        )

    def delete_entry(self, company_id: int, kb_id: int) -> int:
        return self.execute("DELETE FROM KnowledgeBase WHERE id = %s AND company_id = %s", (kb_id, company_id))
