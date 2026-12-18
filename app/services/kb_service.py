"""Knowledge-Base recommendation service (SRS FR-3.12 to FR-3.14)."""

from typing import Any


def recommend_entries(
    company_id: int,
    category: str | None,
    query_text: str,
    kb_entries: list[dict[str, Any]],
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Recommend relevant KB entries to agents for human decision-making."""
    scoped_entries = [e for e in kb_entries if int(e["company_id"]) == int(company_id)]
    if not scoped_entries:
        return []

    query_tokens = {tok.lower() for tok in query_text.split() if len(tok) > 2}
    scored: list[tuple[dict[str, Any], float]] = []

    for entry in scoped_entries:
        score = 0.0
        if category and entry.get("category") and entry["category"].lower() == category.lower():
            score += 0.5
        entry_text = f"{entry.get('title', '')} {entry.get('content', '')}".lower()
        if query_tokens:
            overlap = sum(1 for tok in query_tokens if tok in entry_text)
            score += min(0.5, overlap / max(len(query_tokens), 1))
        if score > 0:
            scored.append((entry, round(score, 4)))

    scored.sort(key=lambda item: item[1], reverse=True)
    return [
        {
            "kb_id": entry["id"],
            "title": entry.get("title"),
            "category": entry.get("category"),
            "snippet": (entry.get("content") or "")[:200],
            "relevance_score": relevance,
        }
        for entry, relevance in scored[:limit]
    ]
