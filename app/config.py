"""Application configuration loaded from environment variables."""

import os


def _normalize_database_url(raw_url: str | None) -> str:
    """Use SQLite locally when DATABASE_URL is unset, and normalize Postgres URLs.

    Some cloud platforms (including older Render examples and Heroku) provide
    URLs starting with ``postgres://``, while SQLAlchemy 2.x requires
    ``postgresql://``. Also explicitly handle SQLAlchemy 2.1's default
    ``psycopg`` (v3) dialect.
    """
    if not raw_url or not raw_url.strip():
        return "sqlite:///./notes.db"

    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


APP_NAME = os.getenv("APP_NAME", "CloudNotes")
APP_ENV = os.getenv("APP_ENV", "development")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
DATABASE_URL = _normalize_database_url(os.getenv("DATABASE_URL"))
IS_SQLITE = DATABASE_URL.startswith("sqlite")
DATABASE_BACKEND = "sqlite" if IS_SQLITE else "postgresql"
