"""Server-side Role-Based Access Control (SRS 2.3, FR-1.5, NFR-2)."""

from functools import wraps
from flask import jsonify, session

ROLE_SUPER_ADMIN = "super_admin"
ROLE_COMPANY_ADMIN = "company_admin"
ROLE_DEPARTMENT_MANAGER = "department_manager"
ROLE_SUPPORT_AGENT = "support_agent"
ROLE_CUSTOMER = "customer"

ALL_ROLES = {
    ROLE_SUPER_ADMIN,
    ROLE_COMPANY_ADMIN,
    ROLE_DEPARTMENT_MANAGER,
    ROLE_SUPPORT_AGENT,
    ROLE_CUSTOMER,
}


def roles_required(*allowed_roles: str):
    """Enforce server-side role authorization on a Flask route."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user_role = session.get("role")
            if not user_role:
                return jsonify({
                    "success": False,
                    "data": None,
                    "error": {"code": "UNAUTHORIZED", "message": "Authentication required."},
                }), 401
            if user_role not in allowed_roles:
                return jsonify({
                    "success": False,
                    "data": None,
                    "error": {"code": "FORBIDDEN", "message": "Insufficient role permissions."},
                }), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator
