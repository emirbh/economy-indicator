import datetime

import requests

from economy_indicator.sources.base import SourceUnavailable

BASE_URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/mts/{table}"


def fetch(source_series_id: str) -> list[tuple[datetime.date, float]]:
    """
    source_series_id is one of:
      - "mts_table_1"                        -> monthly budget deficit/surplus, % none (raw $)
      - "mts_table_9:<classification_desc>"  -> monthly receipt/outlay for that classification (e.g. Customs Duties)
    """
    if ":" in source_series_id:
        table, classification = source_series_id.split(":", 1)
    else:
        table, classification = source_series_id, None

    url = BASE_URL.format(table=table)
    params = {"sort": "-record_date", "page[size]": "500"}
    if classification:
        params["filter"] = f"classification_desc:eq:{classification}"

    try:
        resp = requests.get(url, params=params, timeout=30)
    except requests.RequestException as exc:
        raise SourceUnavailable(f"Treasury request failed for {source_series_id}: {exc}") from exc

    if resp.status_code != 200:
        raise SourceUnavailable(f"Treasury endpoint unavailable: {source_series_id} ({resp.status_code})")

    rows = resp.json().get("data", [])
    observations: list[tuple[datetime.date, float]] = []
    for row in rows:
        date_str = row.get("record_date")
        amount_str = row.get("current_month_rcpt_outly_amt") or row.get("current_month_dfct_sur_amt")
        if not date_str or amount_str in (None, ""):
            continue
        try:
            date = datetime.date.fromisoformat(date_str)
            value = float(amount_str)
        except ValueError:
            continue
        observations.append((date, value))
    return observations
