"""Analytics and CSV export service computed from PostgreSQL records (SRS FR-9.1 to FR-9.6)."""

import csv
import io
from typing import Any


def export_rows_to_csv(rows: list[dict[str, Any]], fieldnames: list[str]) -> str:
    """Serialize database analytics rows into CSV text."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue()
