from os import environ
from pathlib import Path

import click
from flask import Flask

from src.services.database import Database


def create_app() -> Flask:
    app = Flask(__name__)
    database_path = environ.get("CAREER_PORTAL_DATABASE") or Path(app.instance_path) / "career_portal.db"
    database = Database(database_path)
    app.extensions["database"] = database

    @app.cli.command("init-db")
    def init_db() -> None:
        database.initialize()
        click.echo(f"Database initialized: {database.path}")

    @app.get("/healthz")
    def health() -> str:
        return "ok\n"

    return app
