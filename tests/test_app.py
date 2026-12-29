"""Automated API tests for CloudNotes."""

import importlib
import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Create a FastAPI test client backed by an isolated temp SQLite database."""
    db_file = tmp_path / "test_notes.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("APP_VERSION", "1.0.0-test")

    import app.config as config
    import app.database as database
    import app.main as main
    import app.models as models

    importlib.reload(config)
    importlib.reload(database)
    importlib.reload(models)
    importlib.reload(main)

    with TestClient(main.app) as test_client:
        yield test_client


def test_normalize_postgres_url():
    """Render/Heroku postgres:// URLs should be normalized for SQLAlchemy 2.x."""
    from app.config import _normalize_database_url

    assert (
        _normalize_database_url("postgres://user:pass@host:5432/db")
        == "postgresql://user:pass@host:5432/db"
    )
    assert (
        _normalize_database_url("postgresql://user:pass@host:5432/db")
        == "postgresql://user:pass@host:5432/db"
    )
    assert _normalize_database_url("") == "sqlite:///./notes.db"
    assert _normalize_database_url(None) == "sqlite:///./notes.db"


def test_postgres_engine_driver_available():
    """Ensure SQLAlchemy can load the PostgreSQL driver without error."""
    from sqlalchemy import create_engine

    from app.config import _normalize_database_url

    engine = create_engine(_normalize_database_url("postgres://user:pass@localhost:5432/db"))
    assert engine.dialect.name == "postgresql"
    engine.dispose()


def test_health_endpoint(client):
    """Health check returns 200 with DB connectivity details."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "sqlite"
    assert data["database_connected"] is True
    assert data["environment"] == "testing"
    assert data["version"] == "1.0.0-test"


def test_frontend_loads(client):
    """Root path serves the HTML UI."""
    response = client.get("/")
    assert response.status_code == 200
    assert "CloudNotes" in response.text


def test_crud_note_lifecycle(client):
    """Create, read, filter, update, and delete a note."""
    # Initially empty
    assert client.get("/api/notes").json() == []

    # Create
    create_res = client.post(
        "/api/notes",
        json={
            "title": "Deploy to Render",
            "content": "Push repo to GitHub and connect Blueprint",
            "priority": "high",
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    note_id = created["id"]
    assert created["title"] == "Deploy to Render"
    assert created["priority"] == "high"
    assert created["is_completed"] is False

    # Read single
    get_res = client.get(f"/api/notes/{note_id}")
    assert get_res.status_code == 200
    assert get_res.json()["id"] == note_id

    # Filter active
    assert len(client.get("/api/notes?completed=false").json()) == 1
    assert len(client.get("/api/notes?completed=true").json()) == 0

    # Update (mark completed)
    patch_res = client.patch(
        f"/api/notes/{note_id}",
        json={"is_completed": True, "priority": "low"},
    )
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["is_completed"] is True
    assert updated["priority"] == "low"

    # Filter completed
    assert len(client.get("/api/notes?completed=true").json()) == 1
    assert len(client.get("/api/notes?completed=false").json()) == 0

    # Delete
    del_res = client.delete(f"/api/notes/{note_id}")
    assert del_res.status_code == 204
    assert client.get(f"/api/notes/{note_id}").status_code == 404


def test_validation_and_not_found(client):
    """Invalid input returns 422 and missing records return 404."""
    assert (
        client.post("/api/notes", json={"title": "   ", "priority": "low"}).status_code
        == 422
    )
    assert (
        client.post("/api/notes", json={"title": "Test", "priority": "urgent"}).status_code
        == 422
    )
    assert client.get("/api/notes/999").status_code == 404
    assert client.patch("/api/notes/999", json={"title": "Nope"}).status_code == 404
    assert client.delete("/api/notes/999").status_code == 404
    assert os.getenv("APP_ENV") == "testing"
