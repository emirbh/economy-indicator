"""
Turns a raw (date, level) series from a source API into the units an
indicator actually calls for (e.g. FRED's CPILFESL is an index level;
the catalog entry that uses it wants "3 month % change, annualized").

`frequency` picks the lookback lag: monthly=1 period/month, quarterly=1
period/quarter, weekly=1 period/week. Transforms that need a fixed lag
(yoy, 3-month change) convert that lag into a period count accordingly.
"""

import datetime

PERIODS_PER_YEAR = {"daily": 365, "weekly": 52, "monthly": 12, "quarterly": 4}


def apply(transform: str, frequency: str, series: list[tuple[datetime.date, float]]) -> list[tuple[datetime.date, float]]:
    if transform == "level" or not series:
        return series
    if transform == "yoy_pct":
        return _lagged_pct_change(series, _lag_for_year(frequency))
    if transform == "mom_pct":
        return _lagged_pct_change(series, 1)
    if transform == "mom_pct_saar":
        return _lagged_pct_change_annualized(series, 1, periods_per_year=_periods_per_year(frequency))
    if transform == "pct_change_3m_saar":
        lag = 3 if frequency == "monthly" else 1
        return _lagged_pct_change_annualized(series, lag, periods_per_year=_periods_per_year(frequency) / lag)
    if transform == "mom_diff_3m_avg":
        return _diff_then_rolling_avg(series, window=3)
    raise ValueError(f"Unknown transform: {transform}")


def _lag_for_year(frequency: str) -> int:
    return PERIODS_PER_YEAR.get(frequency, 12)


def _periods_per_year(frequency: str) -> float:
    return float(PERIODS_PER_YEAR.get(frequency, 12))


def _lagged_pct_change(series, lag: int) -> list[tuple[datetime.date, float]]:
    out = []
    for i in range(lag, len(series)):
        prior_date, prior_val = series[i - lag]
        date, val = series[i]
        if prior_val == 0:
            continue
        out.append((date, (val / prior_val - 1) * 100))
    return out


def _lagged_pct_change_annualized(series, lag: int, periods_per_year: float) -> list[tuple[datetime.date, float]]:
    out = []
    for i in range(lag, len(series)):
        prior_date, prior_val = series[i - lag]
        date, val = series[i]
        if prior_val <= 0 or val <= 0:
            continue
        growth = (val / prior_val) ** (periods_per_year / lag) - 1
        out.append((date, growth * 100))
    return out


def _diff_then_rolling_avg(series, window: int) -> list[tuple[datetime.date, float]]:
    diffs = [(series[i][0], series[i][1] - series[i - 1][1]) for i in range(1, len(series))]
    out = []
    for i in range(window - 1, len(diffs)):
        window_vals = [v for _, v in diffs[i - window + 1: i + 1]]
        out.append((diffs[i][0], sum(window_vals) / len(window_vals)))
    return out
