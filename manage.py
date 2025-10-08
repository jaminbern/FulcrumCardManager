"""Command-line entry point for Fulcrum Card Manager tooling."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from app.database import get_engine, session_scope
from app.models import Base
from app.services.configuration import resolve_configuration
from app.services.loader import load_yaml
from app.services.reporting import refresh_next_runs

app = typer.Typer(help="Manage the Fulcrum Card Manager reference database")


def _resolve_db_url(database_url: Optional[str]) -> str:
    from app.database import DEFAULT_DATABASE_URL

    return database_url or DEFAULT_DATABASE_URL


@app.command()
def init_db(database_url: Optional[str] = typer.Option(None)) -> None:
    """Create all tables in the configured database."""

    engine = get_engine(_resolve_db_url(database_url))
    Base.metadata.create_all(engine)
    typer.echo("Database schema created")


@app.command()
def seed(
    data_file: Path = typer.Argument(..., exists=True, readable=True),
    database_url: Optional[str] = typer.Option(None),
) -> None:
    """Load structured YAML data into the database."""

    engine = get_engine(_resolve_db_url(database_url))
    with session_scope(engine) as session:
        load_yaml(session, data_file)
    typer.echo(f"Seeded database using {data_file}")


@app.command()
def config(
    client_code: str = typer.Argument(...),
    product_code: str = typer.Argument(...),
    database_url: Optional[str] = typer.Option(None),
) -> None:
    """Print the effective configuration for a client/product pair."""

    engine = get_engine(_resolve_db_url(database_url))
    with session_scope(engine) as session:
        resolution = resolve_configuration(session, client_code, product_code)
    typer.echo(resolution.effective_config)


@app.command()
def schedule(database_url: Optional[str] = typer.Option(None)) -> None:
    """Recompute and display reporting schedules."""

    engine = get_engine(_resolve_db_url(database_url))
    with session_scope(engine) as session:
        profiles = refresh_next_runs(session)
        for profile in profiles:
            typer.echo(
                f"{profile.client_product.client.code} / {profile.client_product.product.code}"
                f" - {profile.name}: next run {profile.next_run_at}"
            )


if __name__ == "__main__":
    app()
