"""Pydantic schemas for request validation and API responses."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

PriorityLevel = Literal["low", "medium", "high"]


class NoteCreate(BaseModel):
    """Payload to create a new note."""

    title: str = Field(..., min_length=1, max_length=120, examples=["Learn Docker"])
    content: str = Field(
        default="",
        max_length=1000,
        examples=["Write Dockerfile and test container locally"],
    )
    priority: PriorityLevel = Field(default="medium")


class NoteUpdate(BaseModel):
    """Payload to partially update an existing note."""

    title: str | None = Field(default=None, min_length=1, max_length=120)
    content: str | None = Field(default=None, max_length=1000)
    priority: PriorityLevel | None = Field(default=None)
    is_completed: bool | None = Field(default=None)


class NoteResponse(BaseModel):
    """Serialized note returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    priority: PriorityLevel
    is_completed: bool
    created_at: datetime
    updated_at: datetime


class HealthResponse(BaseModel):
    """Service health response used by Render, Docker, and monitoring tools."""

    status: str
    app: str
    environment: str
    version: str
    database: str
    database_connected: bool
    uptime_seconds: int
