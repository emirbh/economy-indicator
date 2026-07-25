import logging
from pathlib import Path
from typing import Optional

import typer

from economy_indicator import catalog
from economy_indicator.collectors import runner
from economy_indicator.config import DATA_DIR
from economy_indicator.db import get_session, init_db
from economy_indicator.reporting import html_report

app = typer.Typer(help="Economy indicator tracker: init-db, collect, report")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@app.command("init-db")
def init_db_command() -> None:
    """Create the schema and seed the full indicator catalog."""
    init_db()
    with get_session() as session:
        catalog.seed(session)
    typer.echo(f"Initialized database with {len(catalog.CATEGORIES)} categories and "
               f"{len(catalog.INDICATORS)} indicators.")


@app.command()
def collect(
    category: Optional[str] = typer.Option(None, help="Only collect this category slug"),
    source: Optional[str] = typer.Option(None, help="Only collect from this source (fred, eia, treasury, fed_csv, yfinance)"),
) -> None:
    """Run all automated collectors, upsert observations, log per-source results."""
    with get_session() as session:
        results = runner.collect(session, category_slug=category, source=source)
    for source_name, bucket in sorted(results.items()):
        typer.echo(f"{source_name}: {bucket['ok']} ok, {bucket['failed']} failed")
        for msg in bucket["messages"]:
            typer.echo(f"    {msg}")


@app.command()
def report(
    output: Path = typer.Option(DATA_DIR / "report.html", help="Output HTML file path"),
) -> None:
    """Render the full HTML dashboard grouped by category."""
    with get_session() as session:
        html_report.generate(session, output)
    typer.echo(f"Report written to {output}")


if __name__ == "__main__":
    app()
