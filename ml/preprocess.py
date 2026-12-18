"""Text preprocessing utilities for complaint classification."""

import re


def clean_complaint_text(text: str) -> str:
    """Normalize whitespace and basic noise while preserving semantic tokens."""
    text = (text or "").strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text
