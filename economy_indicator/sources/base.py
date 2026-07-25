import datetime
from typing import Protocol


class SourceClient(Protocol):
    """Every source client exposes fetch(series) -> list[(date, value)]."""

    def fetch(self, source_series_id: str) -> list[tuple[datetime.date, float]]:
        ...


class SourceUnavailable(Exception):
    """Raised when a source can't be reached (missing key, network, bad series id)."""
