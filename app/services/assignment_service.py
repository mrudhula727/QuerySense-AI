"""Department and agent assignment recommendation service (SRS FR-4.2 to FR-4.4)."""

from typing import Any


def suggest_assignment(
    company_id: int,
    category: str | None,
    category_mappings: list[dict[str, Any]] | None = None,
    agent_workloads: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Suggest a target department from category mappings and the least-loaded active agent."""
    _ = company_id
    department_id = None
    reason = "No matching category-to-department mapping found."

    if category and category_mappings:
        for mapping in category_mappings:
            if (mapping.get("category") or "").lower() == category.lower():
                department_id = mapping.get("department_id")
                reason = f"Matched category '{category}' to department."
                break

    agent_id = None
    if department_id and agent_workloads:
        dept_agents = [
            a for a in agent_workloads
            if a.get("department_id") == department_id and a.get("is_active", True)
        ]
        if dept_agents:
            least_loaded = min(dept_agents, key=lambda a: a.get("open_ticket_count", 0))
            agent_id = least_loaded.get("agent_id")
            reason += " Selected least-loaded active agent."

    return {
        "department_id": department_id,
        "agent_id": agent_id,
        "reason": reason,
    }
