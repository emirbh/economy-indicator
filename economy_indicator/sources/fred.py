import csv
import datetime
import io

import requests

from economy_indicator.sources.base import SourceUnavailable

CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"


def fetch(source_series_id: str) -> list[tuple[datetime.date, float]]:
    """Pull a series from FRED's public CSV endpoint (no API key required)."""
    try:
        resp = requests.get(CSV_URL, params={"id": source_series_id}, timeout=30)
    except requests.RequestException as exc:
        raise SourceUnavailable(f"FRED request failed for {source_series_id}: {exc}") from exc

    if resp.status_code != 200 or not resp.text.startswith("observation_date"):
        raise SourceUnavailable(f"FRED series not found or unavailable: {source_series_id}")

    reader = csv.reader(io.StringIO(resp.text))
    header = next(reader, None)
    if not header or len(header) < 2:
        raise SourceUnavailable(f"Unexpected FRED CSV format for {source_series_id}")

    observations: list[tuple[datetime.date, float]] = []
    for row in reader:
        if len(row) < 2:
            continue
        date_str, value_str = row[0], row[1]
        if value_str in ("", ".", "NA"):
            continue
        try:
            date = datetime.date.fromisoformat(date_str)
            value = float(value_str)
        except ValueError:
            continue
        observations.append((date, value))
    return observations
