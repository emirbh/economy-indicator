import datetime
import io

import pandas as pd
import requests

from economy_indicator.sources.base import SourceUnavailable

GSCPI_URL = "https://www.newyorkfed.org/medialibrary/research/interactives/gscpi/downloads/gscpi_data.xls"
RECESSION_PROB_URL = "https://www.newyorkfed.org/medialibrary/media/research/capital_markets/allmonth.xls"


def fetch(source_series_id: str) -> list[tuple[datetime.date, float]]:
    if source_series_id == "ny_fed_gscpi":
        return _fetch_gscpi()
    if source_series_id == "ny_fed_recession_prob":
        return _fetch_recession_prob()
    raise SourceUnavailable(f"Unknown fed_csv series id: {source_series_id}")


def _download(url: str) -> bytes:
    try:
        resp = requests.get(url, timeout=30)
    except requests.RequestException as exc:
        raise SourceUnavailable(f"fed_csv request failed for {url}: {exc}") from exc
    if resp.status_code != 200:
        raise SourceUnavailable(f"fed_csv endpoint unavailable: {url} ({resp.status_code})")
    return resp.content


def _fetch_gscpi() -> list[tuple[datetime.date, float]]:
    content = _download(GSCPI_URL)
    try:
        df = pd.read_excel(io.BytesIO(content), sheet_name="GSCPI Monthly Data", header=0)
    except (ValueError, KeyError) as exc:
        raise SourceUnavailable(f"Could not parse GSCPI workbook: {exc}") from exc
    return _extract_date_value_columns(df, date_col="Date", value_col="GSCPI")


def _fetch_recession_prob() -> list[tuple[datetime.date, float]]:
    content = _download(RECESSION_PROB_URL)
    try:
        df = pd.read_excel(io.BytesIO(content), sheet_name="rec_prob", header=0)
    except (ValueError, KeyError) as exc:
        raise SourceUnavailable(f"Could not parse NY Fed recession probability workbook: {exc}") from exc
    return _extract_date_value_columns(df, date_col="Date", value_col="Rec_prob")


def _extract_date_value_columns(df: pd.DataFrame, date_col: str, value_col: str) -> list[tuple[datetime.date, float]]:
    if date_col not in df.columns or value_col not in df.columns:
        raise SourceUnavailable(f"Expected columns '{date_col}'/'{value_col}' not found; got {list(df.columns)}")

    observations: list[tuple[datetime.date, float]] = []
    for date_val, value_val in zip(df[date_col], df[value_col]):
        date = _coerce_date(date_val)
        if date is None or pd.isna(value_val):
            continue
        observations.append((date, float(value_val)))
    return observations


def _coerce_date(value) -> datetime.date | None:
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    try:
        return pd.to_datetime(value).date()
    except (ValueError, TypeError):
        return None
