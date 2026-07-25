import datetime

import pandas as pd
import yfinance as yf

from economy_indicator.sources.base import SourceUnavailable

LOOKBACK_START = "2024-06-01"
INDEX_BASE_DATE = "2025-01-01"  # matches the PDF's "index (0 = January 2025)" convention


def fetch(source_series_id: str) -> list[tuple[datetime.date, float]]:
    """
    source_series_id is one of:
      - "TICKER1,TICKER2,..."   -> equal-weighted average % total return, indexed to 0 at INDEX_BASE_DATE
      - "TICKERA-TICKERB"       -> % return spread of A minus B, indexed to 0 at INDEX_BASE_DATE
    """
    if "-" in source_series_id and "," not in source_series_id:
        return _fetch_spread(*source_series_id.split("-", 1))
    tickers = [t.strip() for t in source_series_id.split(",")]
    return _fetch_equal_weight_index(tickers)


def _download_closes(ticker: str) -> pd.Series:
    try:
        data = yf.download(ticker, start=LOOKBACK_START, progress=False, auto_adjust=True)
    except Exception as exc:  # yfinance raises a variety of exception types
        raise SourceUnavailable(f"yfinance download failed for {ticker}: {exc}") from exc
    if data is None or data.empty:
        raise SourceUnavailable(f"yfinance returned no data for {ticker}")
    closes = data["Close"]
    if hasattr(closes, "iloc") and closes.ndim > 1:
        closes = closes.iloc[:, 0]
    return closes


def _index_to_base(series: pd.Series) -> pd.Series:
    base_idx = series.index.searchsorted(pd.Timestamp(INDEX_BASE_DATE))
    base_idx = min(base_idx, len(series) - 1)
    base_value = series.iloc[base_idx]
    return series / base_value * 100 - 100


def _fetch_equal_weight_index(tickers: list[str]) -> list[tuple[datetime.date, float]]:
    series_by_ticker = {t: _download_closes(t) for t in tickers}
    frame = pd.concat(series_by_ticker, axis=1).dropna()
    indexed = frame.apply(_index_to_base, axis=0)
    avg = indexed.mean(axis=1)
    return [(idx.date(), float(val)) for idx, val in avg.items()]


def _fetch_spread(ticker_a: str, ticker_b: str) -> list[tuple[datetime.date, float]]:
    a, b = _download_closes(ticker_a), _download_closes(ticker_b)
    frame = pd.concat({"a": a, "b": b}, axis=1).dropna()
    ret_a = _index_to_base(frame["a"])
    ret_b = _index_to_base(frame["b"])
    spread = ret_a - ret_b
    return [(idx.date(), float(val)) for idx, val in spread.items()]
