"""Mimir backend: GET/POST /api/memories."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database import fetch_all, fetch_one, insert

router = APIRouter(prefix="/api/memories", tags=["memories"])


class MemoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="person", pattern="^(person|place|note)$")
    relation: str | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    photo_url: str | None = Field(default=None, max_length=500)


class Memory(BaseModel):
    id: int
    name: str
    category: str
    relation: str | None
    description: str | None
    photo_url: str | None
    created_at: str


@router.get("", response_model=list[Memory])
def list_memories(category: str | None = None):
    """Return stored memories, newest first, optionally filtered by category."""
    if category:
        return fetch_all(
            "SELECT * FROM memories WHERE category = ? ORDER BY id DESC",
            (category,),
        )
    return fetch_all("SELECT * FROM memories ORDER BY id DESC")


@router.post("", response_model=Memory)
def create_memory(memory: MemoryCreate):
    """Store a new person, place or note memory."""
    created_at = datetime.now().isoformat(timespec="seconds")
    memory_id = insert(
        """
        INSERT INTO memories (name, category, relation, description, photo_url, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            memory.name.strip(),
            memory.category,
            memory.relation,
            memory.description,
            memory.photo_url,
            created_at,
        ),
    )
    saved = fetch_one("SELECT * FROM memories WHERE id = ?", (memory_id,))
    if saved is None:
        raise HTTPException(status_code=500, detail="Memory could not be saved")
    return saved
