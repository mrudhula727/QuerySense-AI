"""Prediction interface callable from Flask (SRS FR-3.3 to FR-3.5)."""

import os
from pathlib import Path
from typing import Any
import joblib

from ml.preprocess import clean_complaint_text

_MODEL_CACHE: dict[str, Any] = {"path": None, "pipeline": None}


def _load_pipeline(model_path: str) -> Any | None:
    """Load the persisted Joblib pipeline if present, caching across calls."""
    if _MODEL_CACHE["path"] == model_path and _MODEL_CACHE["pipeline"] is not None:
        return _MODEL_CACHE["pipeline"]

    path_obj = Path(model_path)
    if not path_obj.exists():
        return None

    pipeline = joblib.load(path_obj)
    _MODEL_CACHE["path"] = model_path
    _MODEL_CACHE["pipeline"] = pipeline
    return pipeline


def get_model_status() -> dict[str, Any]:
    """Return whether the trained ML pipeline artifact is loaded/available."""
    model_path = os.getenv("ML_MODEL_PATH", "ml/artifacts/complaint_classifier.joblib")
    return {"model_path": model_path, "available": Path(model_path).exists()}


def predict_category(text: str) -> dict[str, Any]:
    """Predict complaint category with confidence indicator and manual-review fallback."""
    model_path = os.getenv("ML_MODEL_PATH", "ml/artifacts/complaint_classifier.joblib")
    threshold = float(os.getenv("ML_CONFIDENCE_THRESHOLD", "0.55"))

    pipeline = _load_pipeline(model_path)
    if pipeline is None:
        return {
            "predicted_category": None,
            "confidence": None,
            "needs_manual_review": True,
            "model_version": "unavailable",
            "status": "unavailable",
        }

    cleaned = clean_complaint_text(text)
    if not cleaned:
        return {
            "predicted_category": None,
            "confidence": 0.0,
            "needs_manual_review": True,
            "model_version": Path(model_path).name,
            "status": "uncertain",
        }

    predicted = str(pipeline.predict([cleaned])[0])
    confidence: float | None = None
    if hasattr(pipeline, "predict_proba"):
        probs = pipeline.predict_proba([cleaned])[0]
        confidence = round(float(max(probs)), 4)

    needs_review = confidence is None or confidence < threshold
    return {
        "predicted_category": predicted,
        "confidence": confidence,
        "needs_manual_review": needs_review,
        "model_version": Path(model_path).name,
        "status": "uncertain" if needs_review else "ok",
    }
