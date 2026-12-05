"""Mimir backend: GET/POST /api/routines and PATCH /api/routines/{id}/complete."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database import fetch_all, fetch_one, insert, update

router = APIRouter(prefix="/api/routines", tags=["routines"])


class RoutineCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    time_of_day: str = Field(
        pattern=r"^([01]\d|2[0-3]):[0-5]\d$",
        description="Daily time in 24h HH:MM format, e.g. 08:30",
    )


class Routine(BaseModel):
    id: int
    title: str
    time_of_day: str
    status: str
    last_completed: str | None
    created_at: str


def _get_routine(routine_id: int) -> dict:
    routine = fetch_one("SELECT * FROM routines WHERE id = ?", (routine_id,))
    if routine is None:
        raise HTTPException(status_code=404, detail="Routine not found")
    return routine


@router.get("", response_model=list[Routine])
def list_routines(status: str | None = None):
    """Return daily routines in scheduled order, optionally filtered by status."""
    if status:
        return fetch_all(
            "SELECT * FROM routines WHERE status = ? ORDER BY time_of_day, id",
            (status,),
        )
    return fetch_all("SELECT * FROM routines ORDER BY time_of_day, id")


@router.post("", response_model=Routine)
def create_routine(routine: RoutineCreate):
    """Add a daily routine. New routines start as 'pending'."""
    routine_id = insert(
        "INSERT INTO routines (title, time_of_day, status, created_at) VALUES (?, ?, 'pending', ?)",
        (
            routine.title.strip(),
            routine.time_of_day,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    return _get_routine(routine_id)


@router.patch("/{routine_id}/complete", response_model=Routine)
def complete_routine(routine_id: int):
    """Mark a routine as done ('I Did This') and stamp the completion time."""
    _get_routine(routine_id)
    update(
        "UPDATE routines SET status = 'done', last_completed = ? WHERE id = ?",
        (datetime.now().isoformat(timespec="seconds"), routine_id),
    )
    return _get_routine(routine_id)
