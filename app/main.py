"""FastAPI entrypoint for the CloudNotes DevOps demo app."""

import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import APP_ENV, APP_NAME, APP_VERSION, DATABASE_BACKEND
from app.database import check_db_connection, get_db, init_db
from app.models import Note, utc_now
from app.schemas import HealthResponse, NoteCreate, NoteResponse, NoteUpdate

START_TIME = time.monotonic()
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema on application startup."""
    init_db()
    yield


app = FastAPI(
    title=f"{APP_NAME} API",
    description="Simple Dockerized Notes & To-Do API built for DevOps & Cloud learning.",
    version=APP_VERSION,
    lifespan=lifespan,
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend() -> FileResponse:
    """Serve the single-page web UI."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health_check():
    """Health check endpoint used by Docker, Render, and uptime monitors."""
    db_ok = check_db_connection()
    payload = HealthResponse(
        status="ok" if db_ok else "degraded",
        app=APP_NAME,
        environment=APP_ENV,
        version=APP_VERSION,
        database=DATABASE_BACKEND,
        database_connected=db_ok,
        uptime_seconds=int(time.monotonic() - START_TIME),
    )
    if not db_ok:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(),
        )
    return payload


@app.get("/api/notes", response_model=list[NoteResponse], tags=["Notes"])
def list_notes(
    completed: bool | None = Query(default=None),
    priority: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """List notes ordered from newest to oldest, with optional filters."""
    stmt = select(Note)
    if completed is not None:
        stmt = stmt.where(Note.is_completed == completed)
    if priority in {"low", "medium", "high"}:
        stmt = stmt.where(Note.priority == priority)
    stmt = stmt.order_by(desc(Note.id))
    return list(db.scalars(stmt).all())


@app.post(
    "/api/notes",
    response_model=NoteResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Notes"],
)
def create_note(payload: NoteCreate, db: Session = Depends(get_db)):
    """Create a new note."""
    note = Note(
        title=payload.title.strip(),
        content=payload.content.strip(),
        priority=payload.priority,
    )
    if not note.title:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Title cannot be blank.",
        )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@app.get("/api/notes/{note_id}", response_model=NoteResponse, tags=["Notes"])
def get_note(note_id: int, db: Session = Depends(get_db)):
    """Fetch a single note by ID."""
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    return note


@app.patch("/api/notes/{note_id}", response_model=NoteResponse, tags=["Notes"])
def update_note(note_id: int, payload: NoteUpdate, db: Session = Depends(get_db)):
    """Update a note's title, content, priority, or completion status."""
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")

    if payload.title is not None:
        cleaned = payload.title.strip()
        if not cleaned:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Title cannot be blank.",
            )
        note.title = cleaned
    if payload.content is not None:
        note.content = payload.content.strip()
    if payload.priority is not None:
        note.priority = payload.priority
    if payload.is_completed is not None:
        note.is_completed = payload.is_completed

    note.updated_at = utc_now()
    db.commit()
    db.refresh(note)
    return note


@app.delete(
    "/api/notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Notes"],
)
def delete_note(note_id: int, db: Session = Depends(get_db)):
    """Delete a note by ID."""
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    db.delete(note)
    db.commit()
