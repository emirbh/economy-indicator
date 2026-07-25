import datetime
import html

from sqlalchemy import select

from economy_indicator.models import Category, Observation, Series
from economy_indicator.reporting.charts import line_chart_base64

CSS = """
:root {
  --bg: #ffffff; --fg: #1a1a1a; --muted: #666; --heading-rule: #1a2b4c; --link: #1a2b4c;
  --th-bg: #f4f6f9; --row-border: #eee; --manual: #a66; --empty: #999; --chart-bg: #ffffff;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #14161a; --fg: #e8e8e8; --muted: #9a9a9a; --heading-rule: #6d85b8; --link: #8fb0e8;
    --th-bg: #1f2329; --row-border: #2a2e35; --manual: #e08a8a; --empty: #888; --chart-bg: #ffffff;
  }
}
html, body { background: var(--bg); }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; padding: 24px;
       max-width: 980px; margin: 0 auto; color: var(--fg); }
h1 { font-size: 22px; margin-bottom: 2px; }
.subtitle { color: var(--muted); margin-top: 0; margin-bottom: 8px; }
.toc { columns: 2; font-size: 13px; margin-bottom: 32px; }
.toc a { color: var(--link); text-decoration: none; }
h2 { font-size: 17px; border-bottom: 2px solid var(--heading-rule); padding-bottom: 6px; margin-top: 36px; }
h3 { font-size: 14px; margin-top: 22px; margin-bottom: 4px; }
.indicator-meta { color: var(--muted); font-size: 11px; margin-bottom: 6px; }
table { width: 100%; border-collapse: collapse; font-size: 13px; margin-bottom: 4px; }
th { text-align: left; padding: 6px 8px; background: var(--th-bg); font-weight: 600; }
td { padding: 6px 8px; border-top: 1px solid var(--row-border); vertical-align: middle; }
.status-manual { color: var(--manual); font-size: 12px; }
.status-automated-empty { color: var(--empty); font-size: 12px; font-style: italic; }
.latest-value { font-weight: 600; font-variant-numeric: tabular-nums; }
.latest-date { color: var(--muted); font-size: 11px; }
img.chart { display: block; background: var(--chart-bg); border-radius: 3px; }
.summary { font-size: 13px; color: var(--muted); margin-bottom: 24px; }
"""


def generate(session, output_path) -> None:
    categories = session.execute(select(Category).order_by(Category.sort_order)).scalars().all()

    total_series = 0
    automated_with_data = 0
    sections_html = []
    toc_html = []

    for category in categories:
        toc_html.append(f'<a href="#{category.slug}">{html.escape(category.name)}</a>')
        indicator_blocks = []
        for indicator in category.indicators:
            rows = []
            for series in indicator.series:
                total_series += 1
                rows.append(_series_row(session, series))
                if series.status == "automated":
                    latest = _latest_observation(session, series.id)
                    if latest is not None:
                        automated_with_data += 1
            indicator_blocks.append(f"""
            <h3>{html.escape(indicator.name)}</h3>
            <div class="indicator-meta">{html.escape(indicator.unit or "")} · PDF p.{indicator.page_ref}</div>
            <table>
              <tr><th>Series</th><th>Latest</th><th>Chart / status</th></tr>
              {"".join(rows)}
            </table>
            """)
        sections_html.append(f"""
        <h2 id="{category.slug}">{html.escape(category.name)}</h2>
        {"".join(indicator_blocks)}
        """)

    generated_at = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    page = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Economy Indicator Report</title>
<style>{CSS}</style></head>
<body>
<h1>Economy Indicator Report</h1>
<p class="subtitle">Generated {generated_at}</p>
<p class="summary">{total_series} series catalogued, {automated_with_data} with live automated data.
Series marked <span class="status-manual">manual</span> require a paid/proprietary source
(see note) and are not collected automatically.</p>
<div class="toc">{"".join(f'<div>{a}</div>' for a in toc_html)}</div>
{"".join(sections_html)}
</body></html>
"""
    with open(output_path, "w") as f:
        f.write(page)


def _latest_observation(session, series_id: int) -> Observation | None:
    return session.execute(
        select(Observation).where(Observation.series_id == series_id).order_by(Observation.date.desc()).limit(1)
    ).scalar_one_or_none()


def _series_row(session, series: Series) -> str:
    label = html.escape(series.label)
    if series.status == "manual":
        note = html.escape(series.note or "No automated source available")
        return f'<tr><td>{label}</td><td>—</td><td class="status-manual">⚠️ manual — {note}</td></tr>'

    observations = session.execute(
        select(Observation).where(Observation.series_id == series.id).order_by(Observation.date)
    ).scalars().all()

    if not observations:
        return (f'<tr><td>{label}</td><td>—</td>'
                f'<td class="status-automated-empty">no data yet — run `econ-indicator collect`</td></tr>')

    latest = observations[-1]
    chart_uri = line_chart_base64([(o.date, o.value) for o in observations])
    return (f'<tr><td>{label}</td>'
            f'<td><span class="latest-value">{latest.value:,.2f}</span><br>'
            f'<span class="latest-date">{latest.date.isoformat()}</span></td>'
            f'<td><img class="chart" src="{chart_uri}" width="260" height="80"></td></tr>')
