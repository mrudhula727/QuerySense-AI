"""Authentication and salted password hashing helpers (SRS NFR-1, NFR-5)."""

from functools import wraps
from flask import jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash


def hash_password(raw_password: str) -> str:
    """Hash a plaintext password using a salted PBKDF2/scrypt hash."""
    return generate_password_hash(raw_password)


def verify_password(password_hash: str, raw_password: str) -> bool:
    """Verify a plaintext password against a stored salted hash."""
    return check_password_hash(password_hash, raw_password)


def login_required(fn):
    """Require an authenticated user session for the endpoint."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({
                "success": False,
                "data": None,
                "error": {"code": "UNAUTHORIZED", "message": "Authentication required."},
            }), 401
        return fn(*args, **kwargs)

    return wrapper
