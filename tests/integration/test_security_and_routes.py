"""Integration tests for health, RBAC, and tenant isolation (SRS NFR-2, NFR-3)."""

import pytest
from app.security.tenant import TenantIsolationError, assert_tenant_access


def test_health_endpoint(client):
    """Health endpoint should respond 200 with standard envelope."""
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert body["data"]["service"] == "QuerySense AI"


def test_protected_endpoint_requires_auth(client):
    """Protected endpoints must reject unauthenticated requests."""
    resp = client.get("/api/v1/tickets/")
    assert resp.status_code == 401


def test_cross_tenant_access_denied(app):
    """Cross-tenant record access must raise TenantIsolationError."""
    with app.test_request_context():
        from flask import session
        session["user_id"] = 10
        session["company_id"] = 1
        session["role"] = "support_agent"

        assert_tenant_access(1)
        with pytest.raises(TenantIsolationError):
            assert_tenant_access(2)
