"""Configurable rule-based priority suggestion service (SRS FR-3.7, FR-3.8)."""

from typing import Any

DEFAULT_PRIORITY_KEYWORDS: list[tuple[str, tuple[str, ...], str]] = [
    ("Critical", ("fraud", "unauthorized charge", "account hacked", "data breach", "system down"), "critical_security_or_outage"),
    ("High", ("payment failed", "charged twice", "double billing", "refund overdue", "cannot login"), "high_financial_or_access"),
    ("Medium", ("delayed", "incorrect", "invoice", "update", "slow"), "medium_standard_issue"),
]


def suggest_priority(
    company_id: int,
    subject: str,
    description: str,
    predicted_category: str | None = None,
    company_rules: list[dict[str, Any]] | None = None,
) -> dict[str, str]:
    """Suggest a ticket priority using company-configured or documented default rules."""
    _ = (company_id, predicted_category)
    combined_text = f"{subject} {description}".lower()

    if company_rules:
        for rule in company_rules:
            keywords = [kw.strip().lower() for kw in rule.get("keywords", [])]
            if any(kw and kw in combined_text for kw in keywords):
                return {
                    "suggested_priority": rule.get("priority", "Medium"),
                    "matched_rule": rule.get("name", "company_rule"),
                }

    for priority, keywords, rule_name in DEFAULT_PRIORITY_KEYWORDS:
        if any(kw in combined_text for kw in keywords):
            return {"suggested_priority": priority, "matched_rule": rule_name}

    return {"suggested_priority": "Low", "matched_rule": "default_fallback"}
