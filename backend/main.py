"""Mimir backend: FastAPI application entrypoint (localhost only, no cloud calls)."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import DB_PATH, init_db
from routes import caregiver, companion, memories, routines
from scheduler import check_missed_routines, start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    check_missed_routines()  # catch anything already overdue at boot
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="Mimir Backend", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(memories.router)
app.include_router(routines.router)
app.include_router(caregiver.router)
app.include_router(companion.router)


@app.get("/api/health", tags=["health"])
def health():
    return {
        "status": "ok",
        "service": "mimir-backend",
        "database": str(DB_PATH),
    }
