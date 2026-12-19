"""Unit tests for ML predictor, priority rules, similarity isolation, KB, assignment, SLA, and email formatting."""

from datetime import datetime, timedelta
import json
from ml.predictor import predict_category
from app.services.assignment_service import suggest_assignment
from app.services.email_service import build_event_key, format_notification_email
from app.services.kb_service import recommend_entries
from app.services.priority_service import suggest_priority
from app.services.similarity_service import find_similar_tickets
from app.services.sla_service import compute_sla_deadlines, evaluate_ticket_sla


def test_ml_predictor_unavailable_routes_to_manual_review(monkeypatch):
    """When the Joblib artifact does not exist, predictor must flag manual review without crashing."""
    monkeypatch.setenv("ML_MODEL_PATH", "ml/artifacts/nonexistent_model.joblib")
    result = predict_category("My card was charged twice yesterday.")
    assert result["status"] == "unavailable"
    assert result["needs_manual_review"] is True


def test_ml_predictor_with_trained_model():
    """Trained Joblib pipeline should predict Billing & Payments for duplicate card charge complaint."""
    result = predict_category("My debit card was charged twice on invoice and payment failed.")
    assert result["predicted_category"] == "Billing & Payments"
    assert result["confidence"] is not None
    assert result["status"] in ("ok", "uncertain")


def test_priority_rule_suggestion():
    """Priority rules should suggest High for payment failure and Critical for fraud."""
    assert suggest_priority(1, "Payment failed", "My payment failed during checkout.")["suggested_priority"] == "High"
    assert suggest_priority(1, "Fraud alert", "Unauthorized charge on my account.")["suggested_priority"] == "Critical"


def test_similarity_enforces_company_isolation():
    """Similarity retrieval must only return historical tickets from the requesting company."""
    history = [
        {"id": 1, "company_id": 1, "ticket_code": "ACME-1", "subject": "Double charge", "description": "Charged twice on card", "status": "Resolved"},
        {"id": 2, "company_id": 2, "ticket_code": "NOVA-1", "subject": "Double charge", "description": "Charged twice on card", "status": "Resolved"},
    ]
    matches = find_similar_tickets(company_id=1, query_text="Charged twice on card", historical_tickets=history)
    assert len(matches) == 1
    assert matches[0]["ticket_code"] == "ACME-1"


def test_kb_recommendation_and_assignment():
    """KB recommendation and assignment suggestion should scope by company and pick least-loaded agent."""
    kb_entries = [
        {"id": 10, "company_id": 1, "title": "Duplicate Charges", "category": "Billing & Payments", "content": "Verify pending holds vs settled charges."},
        {"id": 11, "company_id": 2, "title": "Duplicate Charges", "category": "Billing & Payments", "content": "Nova internal card guide."},
    ]
    recs = recommend_entries(1, "Billing & Payments", "duplicate charges", kb_entries)
    assert len(recs) == 1
    assert recs[0]["kb_id"] == 10

    assign = suggest_assignment(
        company_id=1,
        category="Billing & Payments",
        category_mappings=[{"category": "Billing & Payments", "department_id": 5}],
        agent_workloads=[
            {"department_id": 5, "agent_id": 101, "is_active": True, "open_ticket_count": 4},
            {"department_id": 5, "agent_id": 102, "is_active": True, "open_ticket_count": 1},
        ],
    )
    assert assign["department_id"] == 5
    assert assign["agent_id"] == 102


def test_sla_overdue_and_pause_detection():
    """Overdue tickets must be detected unless paused in Waiting for Customer."""
    now = datetime(2026, 12, 18, 12, 0, 0)
    deadlines = compute_sla_deadlines(now - timedelta(hours=2), "High")
    assert evaluate_ticket_sla(deadlines["first_response_due_at"], now=now)["is_overdue"] is True
    paused = evaluate_ticket_sla(deadlines["first_response_due_at"], now=now, is_paused=True)
    assert paused["is_overdue"] is False
    assert paused["paused"] is True


def test_resolution_email_formatting_and_idempotency_key():
    """Customer and department resolution emails must contain required SRS FR-5.3/FR-5.4 fields."""
    key1 = build_event_key("ticket_resolved", 42, "customer", "User@Example.com")
    key2 = build_event_key("ticket_resolved", 42, "customer", "user@example.com")
    assert key1 == key2

    payload = {
        "ticket_code": "ACME-1234",
        "issue_summary": "Double charge",
        "resolution_summary": "Refund approved",
        "department": "Billing",
        "assigned_agent": "Sam Agent",
        "category": "Billing & Payments",
        "timestamp": "2026-12-19T11:00:00Z",
        "feedback_url": "/?ticket=42#feedback",
    }
    c_subj, c_body = format_notification_email("ticket_resolved", "customer", payload)
    assert "ACME-1234" in c_subj
    assert "Refund approved" in c_body
    assert "Feedback Link" in c_body

    _, d_body = format_notification_email("ticket_resolved", "department", payload)
    assert "Billing" in d_body
    assert "Sam Agent" in d_body
