"""Health check endpoint."""

from flask import Blueprint, jsonify
from ml.predictor import get_model_status

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health_check():
    """Return service health and ML model availability status."""
    return jsonify({
        "success": True,
        "data": {
            "service": "QuerySense AI",
            "status": "ok",
            "ml_model": get_model_status(),
        },
        "error": None,
    }), 200
