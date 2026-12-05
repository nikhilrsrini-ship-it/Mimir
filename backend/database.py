"""Mimir backend: SQLite connection, schema initialization and query helpers.

All structured data stays on this machine: ./backend/data/companion.db
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Sequence

DATA_DIR = Path(__file__).resolve().parent / "data"
DB_PATH = DATA_DIR / "companion.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    category    TEXT    NOT NULL DEFAULT 'person'
                        CHECK (category IN ('person', 'place', 'note')),
    relation    TEXT,
    description TEXT,
    photo_url   TEXT,
    created_at  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS routines (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    title          TEXT    NOT NULL,
    time_of_day    TEXT    NOT NULL,
    status         TEXT    NOT NULL DEFAULT 'pending'
                           CHECK (status IN ('pending', 'done', 'missed')),
    last_completed TEXT,
    created_at     TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    routine_id  INTEGER REFERENCES routines (id) ON DELETE CASCADE,
    type        TEXT    NOT NULL DEFAULT 'missed_routine',
    message     TEXT    NOT NULL,
    is_resolved INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_routines_status ON routines (status);
CREATE INDEX IF NOT EXISTS idx_alerts_resolved ON alerts (is_resolved);
"""


def get_connection() -> sqlite3.Connection:
    """Open a connection with Row objects and foreign keys enforced."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    """Transactional connection: commits on success, always closes."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create the data directory and all tables if they do not exist."""
    with get_db() as conn:
        conn.executescript(SCHEMA)


def fetch_all(query: str, params: Sequence[Any] = ()) -> list[dict[str, Any]]:
    with get_db() as conn:
        return [dict(row) for row in conn.execute(query, params).fetchall()]


def fetch_one(query: str, params: Sequence[Any] = ()) -> dict[str, Any] | None:
    with get_db() as conn:
        row = conn.execute(query, params).fetchone()
        return dict(row) if row else None


def insert(query: str, params: Sequence[Any] = ()) -> int:
    with get_db() as conn:
        return int(conn.execute(query, params).lastrowid)


def update(query: str, params: Sequence[Any] = ()) -> int:
    """Run a write statement and return the number of affected rows."""
    with get_db() as conn:
        return conn.execute(query, params).rowcount
