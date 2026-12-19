"""Integration tests for routes, UI rendering, RBAC, and tenant isolation (SRS NFR-2, NFR-3)."""

import pytest
from app.security.tenant import TenantIsolationError, assert_tenant_access


def test_health_endpoint(client):
    """Health endpoint should respond 200 with standard envelope."""
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert body["data"]["service"] == "QuerySense AI"


def test_web_views_render(client):
    """Web portals must be separated by authority and redirect guests to login."""
    assert client.get("/login").status_code == 200
    for path in ("/", "/agent", "/admin", "/platform"):
        resp = client.get(path)
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]

    # Customer can only access Customer Portal
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["company_id"] = 1
        sess["role"] = "customer"
    assert client.get("/").status_code == 200
    assert client.get("/agent").status_code == 403
    assert client.get("/admin").status_code == 403
    assert client.get("/platform").status_code == 403

    # Support Agent can only access Agent Workspace
    with client.session_transaction() as sess:
        sess["user_id"] = 2
        sess["company_id"] = 1
        sess["role"] = "support_agent"
    assert client.get("/agent").status_code == 200
    assert client.get("/admin").status_code == 403
    assert client.get("/platform").status_code == 403
    assert client.get("/").status_code == 302

    # Department Manager & Company Admin can access Admin Dashboard and Agent Workspace only
    for role in ("department_manager", "company_admin"):
        with client.session_transaction() as sess:
            sess["user_id"] = 3
            sess["company_id"] = 1
            sess["role"] = role
        assert client.get("/admin").status_code == 200
        assert client.get("/agent").status_code == 200
        assert client.get("/platform").status_code == 403

    # Super Admin can only access Platform Admin Console
    with client.session_transaction() as sess:
        sess["user_id"] = 4
        sess["company_id"] = None
        sess["role"] = "super_admin"
    assert client.get("/platform").status_code == 200
    assert client.get("/admin").status_code == 403
    assert client.get("/agent").status_code == 403
    assert client.get("/").status_code == 302


def test_protected_endpoints_require_auth_and_rbac(client):
    """Protected APIs must reject unauthenticated requests and enforce role checks."""
    assert client.get("/api/v1/tickets/").status_code == 401
    assert client.get("/api/v1/analytics/dashboard").status_code == 401
    assert client.get("/api/v1/companies/platform").status_code == 401

    with client.session_transaction() as sess:
        sess["user_id"] = 5
        sess["company_id"] = 1
        sess["role"] = "customer"

    # Customer cannot access agent/admin/platform routes
    assert client.get("/api/v1/analytics/dashboard").status_code == 403
    assert client.get("/api/v1/companies/platform").status_code == 403
    assert client.post("/api/v1/departments/", json={"name": "Hack"}).status_code == 403


def test_ticket_validation_enforced(client):
    """Invalid complaint submission must return 400 validation error."""
    with client.session_transaction() as sess:
        sess["user_id"] = 5
        sess["company_id"] = 1
        sess["role"] = "customer"

    resp = client.post("/api/v1/tickets/", json={"subject": "Hi", "description": "short"})
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_cross_tenant_and_super_admin_isolation(app):
    """Cross-tenant access and super_admin access to tenant complaint data must be denied."""
    with app.test_request_context():
        from flask import session
        session["user_id"] = 10
        session["company_id"] = 1
        session["role"] = "support_agent"

        assert_tenant_access(1)
        with pytest.raises(TenantIsolationError):
            assert_tenant_access(2)

        session["role"] = "super_admin"
        session["company_id"] = None
        with pytest.raises(TenantIsolationError):
            assert_tenant_access(1)
