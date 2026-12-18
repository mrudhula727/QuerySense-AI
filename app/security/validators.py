"""Input and file upload validators (SRS FR-2.1, FR-2.5, NFR-4, NFR-6)."""

from werkzeug.utils import secure_filename


def validate_ticket_payload(payload: dict) -> tuple[bool, dict[str, str]]:
    """Validate complaint submission subject and description."""
    errors: dict[str, str] = {}
    subject = (payload.get("subject") or "").strip()
    description = (payload.get("description") or "").strip()

    if not subject or len(subject) < 3 or len(subject) > 200:
        errors["subject"] = "Subject must be between 3 and 200 characters."
    if not description or len(description) < 10:
        errors["description"] = "Description must be at least 10 characters."

    return (len(errors) == 0, errors)


def is_allowed_filename(filename: str, allowed_extensions: set[str]) -> tuple[bool, str]:
    """Validate upload filename and extension safely."""
    safe_name = secure_filename(filename or "")
    if not safe_name or "." not in safe_name:
        return False, ""
    ext = safe_name.rsplit(".", 1)[1].lower()
    return (ext in allowed_extensions, safe_name)
