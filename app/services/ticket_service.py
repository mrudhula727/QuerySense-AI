"""Ticket workflow orchestration service (SRS FR-2.1 to FR-2.8, Section 7.1)."""

import uuid
from typing import Any
from ml.predictor import predict_category
from app.services.priority_service import suggest_priority


def generate_ticket_code(company_code: str = "QS") -> str:
    """Generate a unique human-readable ticket identifier."""
    short_hex = uuid.uuid4().hex[:8].upper()
    return f"{company_code.upper()}-{short_hex}"


def run_advisory_analysis(company_id: int, subject: str, description: str) -> dict[str, Any]:
    """Run ML category prediction and priority suggestion safely.

    Failures in ML prediction must never block or roll back ticket creation (FR-2.8).
    """
    combined_text = f"{subject}. {description}".strip()
    try:
        ml_result = predict_category(combined_text)
    except Exception:
        ml_result = {
            "predicted_category": None,
            "confidence": None,
            "needs_manual_review": True,
            "model_version": "unavailable",
            "status": "unavailable",
        }

    priority_result = suggest_priority(
        company_id=company_id,
        subject=subject,
        description=description,
        predicted_category=ml_result.get("predicted_category"),
    )

    return {
        "ai_category_suggestion": ml_result,
        "ai_priority_suggestion": priority_result,
        "is_verified": False,
    }
