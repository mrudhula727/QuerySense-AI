"""Shared JSON response helpers for REST APIs (docs/interfaces.md)."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from flask import jsonify


def _json_safe(value: Any) -> Any:
    """Convert database types (datetime, Decimal) cleanly for JSON responses."""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


def ok(data: Any = None, status: int = 200, meta: dict[str, Any] | None = None):
    """Return a standard success response envelope."""
    body: dict[str, Any] = {"success": True, "data": _json_safe(data), "error": None}
    if meta is not None:
        body["meta"] = _json_safe(meta)
    return jsonify(body), status


def err(code: str, message: str, status: int = 400, details: Any = None):
    """Return a standard error response envelope."""
    error_obj: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        error_obj["details"] = _json_safe(details)
    return jsonify({"success": False, "data": None, "error": error_obj}), status
