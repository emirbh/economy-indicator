# Economy Indicator Tracker

Tracks the ~80 economic/market indicators from J.P. Morgan's "Eye on the
Market — Trump and Iran War Tracker" (June 2026), across 14 sections:
energy, recession indicators, growth, labor, inflation, tariffs, freight,
consumer sentiment, markets, capital markets, fiscal/immigration, oil & gas
production, and delinquencies.

Every indicator from the source report has an entry in the catalog. Roughly
half are backed by **live, free, public data sources** (FRED, EIA, Treasury
FiscalData, NY Fed, Yahoo Finance). The rest rely on paid/proprietary data
the original report used (Bloomberg terminal, Xeneta, Drewry, Cass Freight
Index, ISM, NFIB, Conference Board, S&P Global PMI, forward EPS/P/E
estimates, IPO/M&A deal trackers) — those are catalogued as `manual`, with a
note on the real source, and show up in the report as "no automated source"
rather than being silently dropped.

## Setup

Uses the shared venv at `/Users/emirbh/projects/.venv`.

```bash
/Users/emirbh/projects/.venv/bin/pip install -e ".[dev]"
cp .env.example .env   # optional: add a free EIA API key
```

Only one API key is worth getting: **EIA** (energy prices/production),
free and instant at https://www.eia.gov/opendata/register.php. Without it,
the collector falls back to EIA's shared `DEMO_KEY`, which works but is
rate-limited. FRED, Treasury FiscalData, and the NY Fed CSV downloads need
no key at all.

## Usage

```bash
econ-indicator init-db     # create schema + seed the full ~80-indicator catalog
econ-indicator collect     # fetch live data for every automated series
econ-indicator report      # render data/report.html
```

Filters for `collect`:

```bash
econ-indicator collect --category recession_indicators
econ-indicator collect --source fred
```

Collection is resilient: a missing key or an unreachable source is logged
as a per-series failure (see `collection_logs` table / command output) and
does not abort the run.

## Data model

- `Category` — the 14 report sections.
- `Indicator` — one per chart/concept (e.g. "Crude oil prices").
- `Series` — one per line/region within a chart (e.g. "Brent", "WTI").
  `status` is `automated` or `manual`; automated series carry `source` +
  `source_series_id` (+ optional `transform` to convert a raw index level
  into the % change the report actually shows) and manual series carry a
  `note` naming the real paid source.
- `Observation` — the actual (date, value) time series data.
- `CollectionLog` — one row per source per collection run.

## Tests

```bash
/Users/emirbh/projects/.venv/bin/pytest
```
