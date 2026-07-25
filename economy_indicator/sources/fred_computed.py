import datetime

from economy_indicator.sources import fred


def fetch(source_series_id: str) -> list[tuple[datetime.date, float]]:
    """source_series_id is 'SERIES_A+SERIES_B' -> date-aligned sum of the two FRED series."""
    if "+" not in source_series_id:
        raise ValueError(f"fred_computed expects 'A+B', got {source_series_id!r}")
    id_a, id_b = source_series_id.split("+", 1)
    series_a = dict(fred.fetch(id_a))
    series_b = dict(fred.fetch(id_b))
    common_dates = sorted(set(series_a) & set(series_b))
    return [(d, series_a[d] + series_b[d]) for d in common_dates]
