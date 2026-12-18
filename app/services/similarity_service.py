"""Tenant-scoped similar complaint retrieval using TF-IDF & cosine similarity (SRS FR-3.9 to FR-3.11)."""

from typing import Any
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SIMILARITY_DISCLAIMER = (
    "Similar historical tickets are shown for agent reference only and do not imply complaints are identical."
)


def find_similar_tickets(
    company_id: int,
    query_text: str,
    historical_tickets: list[dict[str, Any]],
    limit: int = 5,
    min_score: float = 0.2,
) -> list[dict[str, Any]]:
    """Compare a new complaint against historical tickets belonging to the same company."""
    scoped_tickets = [t for t in historical_tickets if int(t["company_id"]) == int(company_id)]
    if not query_text.strip() or not scoped_tickets:
        return []

    corpus = [f"{t.get('subject', '')} {t.get('description', '')}".strip() for t in scoped_tickets]
    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform([query_text] + corpus)
    scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()

    ranked = sorted(
        zip(scoped_tickets, scores),
        key=lambda item: float(item[1]),
        reverse=True,
    )

    results: list[dict[str, Any]] = []
    for ticket, score in ranked[:limit]:
        numeric_score = round(float(score), 4)
        if numeric_score < min_score:
            continue
        results.append({
            "ticket_id": ticket["id"],
            "ticket_code": ticket.get("ticket_code"),
            "subject": ticket.get("subject"),
            "status": ticket.get("status"),
            "similarity_score": numeric_score,
            "disclaimer": SIMILARITY_DISCLAIMER,
        })
    return results
