"""Live end-to-end verification script against Neon PostgreSQL (SRS Section 8 Acceptance Criteria)."""

from app import create_app


def verify_live_e2e() -> None:
    app = create_app()
    client = app.test_client()

    # 1. Login as ACME customer
    resp = client.post("/api/v1/auth/login", json={
        "tenant_code": "ACME",
        "email": "customer@acme.demo",
        "password": "DemoPass123!",
    })
    assert resp.status_code == 200, resp.get_json()

    # 2. Submit complaint
    sub = client.post("/api/v1/tickets/", json={
        "subject": "E2E Verification: Payment failed twice",
        "description": "My card was charged twice during checkout on the ACME portal earlier today.",
    })
    assert sub.status_code == 201, sub.get_json()
    created = sub.get_json()["data"]
    ticket_id = created["ticket"]["id"]
    ticket_code = created["ticket"]["ticket_code"]
    assert created["ai_suggestions"]["ai_category_suggestion"]["predicted_category"] == "Billing & Payments"

    # 3. Verify NOVA user cannot see ACME ticket (tenant isolation)
    client.post("/api/v1/auth/login", json={
        "tenant_code": "NOVA",
        "email": "agent@nova.demo",
        "password": "DemoPass123!",
    })
    cross = client.get(f"/api/v1/tickets/{ticket_id}")
    assert cross.status_code == 404, f"Expected 404 cross-tenant denial, got {cross.status_code}"

    # 4. Verify Super Admin cannot access private tickets
    client.post("/api/v1/auth/login", json={
        "email": "superadmin@querysense.demo",
        "password": "DemoPass123!",
    })
    assert client.get("/api/v1/companies/platform").status_code == 200
    assert client.get("/api/v1/tickets/").status_code == 403

    # 5. ACME Agent inspects detail, reviews AI, adds internal note, resolves ticket
    client.post("/api/v1/auth/login", json={
        "tenant_code": "ACME",
        "email": "agent@acme.demo",
        "password": "DemoPass123!",
    })
    detail = client.get(f"/api/v1/tickets/{ticket_id}")
    assert detail.status_code == 200
    detail_data = detail.get_json()["data"]
    assert detail_data["ai_suggestions"] is not None
    assert len(detail_data["similar_complaints"]) >= 1
    assert len(detail_data["kb_recommendations"]) >= 1

    note_resp = client.post(f"/api/v1/tickets/{ticket_id}/responses", json={
        "body": "Internal check: verified duplicate settlement in gateway.",
        "is_internal_note": True,
    })
    assert note_resp.status_code == 201

    res_resp = client.post(f"/api/v1/tickets/{ticket_id}/resolve", json={
        "resolution_summary": "Duplicate charge confirmed and reversed for customer.",
    })
    assert res_resp.status_code == 200
    assert res_resp.get_json()["data"]["status"] == "Resolved"

    # 6. ACME Customer verifies internal note is hidden & submits CSAT feedback
    client.post("/api/v1/auth/login", json={
        "tenant_code": "ACME",
        "email": "customer@acme.demo",
        "password": "DemoPass123!",
    })
    cust_detail = client.get(f"/api/v1/tickets/{ticket_id}").get_json()["data"]
    assert all(not r["is_internal_note"] for r in cust_detail["responses"])

    fb = client.post(f"/api/v1/tickets/{ticket_id}/feedback", json={"rating": 5, "comments": "Fast resolution!"})
    assert fb.status_code == 201

    # 7. ACME Admin processes email outbox & inspects analytics + audit logs
    client.post("/api/v1/auth/login", json={
        "tenant_code": "ACME",
        "email": "admin@acme.demo",
        "password": "DemoPass123!",
    })
    outbox = client.post("/api/v1/notifications/process-outbox")
    assert outbox.status_code == 200
    assert outbox.get_json()["data"]["processed"] >= 1

    analytics = client.get("/api/v1/analytics/dashboard")
    assert analytics.status_code == 200
    summary = analytics.get_json()["data"]["summary"]
    assert summary["total_tickets"] >= 2
    assert summary["resolved_tickets"] >= 2

    print(f"Live Neon E2E verification PASSED for ticket {ticket_code} (id={ticket_id}).")


if __name__ == "__main__":
    verify_live_e2e()
