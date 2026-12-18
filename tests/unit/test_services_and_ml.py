"""Unit tests for ML fallback, priority rules, similarity isolation, and SLA checks (SRS Section 9)."""

from datetime import datetime, timedelta
from ml.predictor import predict_category
from app.services.priority_service import suggest_priority
from app.services.similarity_service import find_similar_tickets
from app.services.sla_service import compute_sla_deadlines, evaluate_ticket_sla


def test_ml_predictor_unavailable_routes_to_manual_review(monkeypatch):
    """When the Joblib artifact does not exist, predictor must flag manual review without crashing."""
    monkeypatch.setenv("ML_MODEL_PATH", "ml/artifacts/nonexistent_model.joblib")
    result = predict_category("My card was charged twice yesterday.")
    assert result["status"] == "unavailable"
    assert result["needs_manual_review"] is True


def test_priority_rule_suggestion():
    """Priority rules should suggest High for payment failure complaints."""
    result = suggest_priority(1, "Payment failed", "My payment failed during checkout.")
    assert result["suggested_priority"] == "High"


def test_similarity_enforces_company_isolation():
    """Similarity retrieval must only return historical tickets from the requesting company."""
    history = [
        {"id": 1, "company_id": 1, "ticket_code": "ACME-1", "subject": "Double charge", "description": "Charged twice on card", "status": "Resolved"},
        {"id": 2, "company_id": 2, "ticket_code": "NOVA-1", "subject": "Double charge", "description": "Charged twice on card", "status": "Resolved"},
    ]
    matches = find_similar_tickets(company_id=1, query_text="Charged twice on card", historical_tickets=history)
    assert len(matches) == 1
    assert matches[0]["ticket_code"] == "ACME-1"


def test_sla_overdue_detection():
    """Overdue tickets must be detected accurately based on due timestamp."""
    now = datetime(2026, 12, 18, 12, 0, 0)
    deadlines = compute_sla_deadlines(now - timedelta(hours=2), "High")
    status = evaluate_ticket_sla(deadlines["first_response_due_at"], now=now)
    assert status["is_overdue"] is True
