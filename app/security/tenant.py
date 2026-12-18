"""Central tenant isolation enforcement (SRS FR-1.7, FR-1.8, FR-1.9, NFR-3)."""

from flask import session
from app.security.rbac import ROLE_SUPER_ADMIN


class TenantIsolationError(PermissionError):
    """Raised when a cross-tenant access attempt is detected."""


def get_current_company_id() -> int | None:
    """Return the authenticated user's company_id from session."""
    return session.get("company_id")


def assert_tenant_access(record_company_id: int) -> None:
    """Ensure the current user is permitted to access a tenant-owned record.

    Platform super admins do not automatically have access to private company complaint records.
    """
    role = session.get("role")
    current_company_id = session.get("company_id")

    if role == ROLE_SUPER_ADMIN:
        raise TenantIsolationError("Super administrators cannot access private complaint data.")

    if current_company_id is None or int(current_company_id) != int(record_company_id):
        raise TenantIsolationError("Cross-tenant access is denied.")
