import datetime
import logging

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from economy_indicator import transforms
from economy_indicator.models import Category, CollectionLog, Indicator, Observation, Series
from economy_indicator.sources import eia, fed_csv, fred, fred_computed, market_data, treasury
from economy_indicator.sources.base import SourceUnavailable

logger = logging.getLogger(__name__)

SOURCE_CLIENTS = {
    "fred": fred,
    "fred_computed": fred_computed,
    "eia": eia,
    "treasury": treasury,
    "fed_csv": fed_csv,
    "yfinance": market_data,
}


def collect(session, category_slug: str | None = None, source: str | None = None) -> dict:
    """
    Fetches every automated Series (optionally filtered by category/source),
    upserts Observations, and writes one CollectionLog row per source
    summarizing the run. Missing API keys or bad series ids are logged as
    per-series failures, not fatal -- the run always completes.
    """
    query = select(Series).join(Indicator).where(Series.status == "automated")
    if source:
        query = query.where(Series.source == source)
    if category_slug:
        query = query.join(Category).where(Category.slug == category_slug)

    series_list = session.execute(query).scalars().all()

    results_by_source: dict[str, dict] = {}
    for series in series_list:
        client = SOURCE_CLIENTS.get(series.source)
        bucket = results_by_source.setdefault(series.source, {"ok": 0, "failed": 0, "messages": []})
        if client is None:
            bucket["failed"] += 1
            bucket["messages"].append(f"{series.slug}: no client registered for source '{series.source}'")
            continue

        try:
            raw = client.fetch(series.source_series_id)
            raw.sort(key=lambda pair: pair[0])
            transformed = transforms.apply(series.transform, series.frequency, raw)
            _upsert_observations(session, series.id, transformed)
            bucket["ok"] += 1
        except SourceUnavailable as exc:
            bucket["failed"] += 1
            bucket["messages"].append(f"{series.slug}: {exc}")
            logger.warning("collection failed for %s: %s", series.slug, exc)
        except Exception as exc:  # keep the run alive on unexpected per-series errors too
            bucket["failed"] += 1
            bucket["messages"].append(f"{series.slug}: unexpected error: {exc}")
            logger.exception("unexpected error collecting %s", series.slug)

    for source_name, bucket in results_by_source.items():
        status = "success" if bucket["failed"] == 0 else ("partial" if bucket["ok"] else "failed")
        message = f"{bucket['ok']} ok, {bucket['failed']} failed"
        if bucket["messages"]:
            message += " | " + "; ".join(bucket["messages"][:10])
        session.add(CollectionLog(source=source_name, run_at=datetime.datetime.utcnow(),
                                   status=status, message=message))

    return results_by_source


def _upsert_observations(session, series_id: int, observations: list[tuple[datetime.date, float]]) -> None:
    if not observations:
        return
    rows = [{"series_id": series_id, "date": d, "value": v} for d, v in observations]
    stmt = sqlite_insert(Observation).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=["series_id", "date"],
        set_={"value": stmt.excluded.value},
    )
    session.execute(stmt)
