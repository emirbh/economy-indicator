import datetime

import requests

from economy_indicator.config import EIA_API_KEY
from economy_indicator.sources.base import SourceUnavailable

BASE_URL = "https://api.eia.gov/v2/seriesid/{series_id}"


def fetch(source_series_id: str) -> list[tuple[datetime.date, float]]:
    """Pull a series from EIA v2's seriesid shortcut (v1-style series IDs, e.g. PET.RWTC.D)."""
    api_key = EIA_API_KEY or "DEMO_KEY"
    url = BASE_URL.format(series_id=source_series_id)
    try:
        resp = requests.get(url, params={"api_key": api_key}, timeout=30)
    except requests.RequestException as exc:
        raise SourceUnavailable(f"EIA request failed for {source_series_id}: {exc}") from exc

    if resp.status_code != 200:
        raise SourceUnavailable(f"EIA series not found or unavailable: {source_series_id} ({resp.status_code})")

    payload = resp.json()
    rows = payload.get("response", {}).get("data", [])
    date_format = payload.get("response", {}).get("dateFormat", "YYYY-MM-DD")

    observations: list[tuple[datetime.date, float]] = []
    for row in rows:
        period = row.get("period")
        value = row.get("value")
        if period is None or value is None:
            continue
        date = _parse_period(period, date_format)
        if date is None:
            continue
        observations.append((date, float(value)))
    return observations


def _parse_period(period: str, date_format: str) -> datetime.date | None:
    try:
        if date_format == "YYYY":
            return datetime.date(int(period), 1, 1)
        if date_format == "YYYY-MM":
            year, month = period.split("-")
            return datetime.date(int(year), int(month), 1)
        return datetime.date.fromisoformat(period)
    except (ValueError, TypeError):
        return None
