"""Mimir backend: APScheduler job that flags overdue routines as 'missed'.

Runs every 60 seconds (started from the FastAPI lifespan). A routine is overdue
when it is still 'pending' and its daily HH:MM time has passed on the demo clock.
Each miss flips the routine to 'missed' and inserts one unresolved alert.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler

from database import fetch_all, fetch_one, insert, update

CHECK_INTERVAL_SECONDS = 60
DEMO_TIME_STEP_MINUTES = 30
CHECK_JOB_ID = "missed_routine_check"

scheduler = BackgroundScheduler()
_time_offset = timedelta(0)


def now() -> datetime:
    """Current demo-aware time: wall clock plus any demo time advance."""
    return datetime.now() + _time_offset


def advance_time(minutes: int = DEMO_TIME_STEP_MINUTES) -> datetime:
    """Shift the demo clock forward and return the new demo time."""
    global _time_offset
    if minutes <= 0:
        raise ValueError("minutes must be positive")
    _time_offset += timedelta(minutes=minutes)
    return now()


def find_overdue_routines(now_dt: datetime | None = None) -> list[dict]:
    """Pending routines whose scheduled HH:MM has already passed today."""
    current = now_dt or now()
    current_hhmm = current.strftime("%H:%M")
    pending = fetch_all("SELECT * FROM routines WHERE status = 'pending'")
    return [routine for routine in pending if routine["time_of_day"] <= current_hhmm]


def _alert_with_routine(alert_id: int) -> dict | None:
    return fetch_one(
        """
        SELECT a.*, r.title AS routine_title, r.time_of_day
        FROM alerts a
        LEFT JOIN routines r ON r.id = a.routine_id
        WHERE a.id = ?
        """,
        (alert_id,),
    )


def check_missed_routines() -> list[dict]:
    """Flip overdue pending routines to 'missed' and alert once per routine."""
    current = now()
    created: list[dict] = []
    for routine in find_overdue_routines(current):
        changed = update(
            "UPDATE routines SET status = 'missed' WHERE id = ? AND status = 'pending'",
            (routine["id"],),
        )
        if not changed:
            continue  # already handled by another tick
        alert_id = insert(
            """
            INSERT INTO alerts (routine_id, type, message, is_resolved, created_at)
            VALUES (?, 'missed_routine', ?, 0, ?)
            """,
            (
                routine["id"],
                f"Missed routine: {routine['title']} (scheduled {routine['time_of_day']})",
                current.isoformat(timespec="seconds"),
            ),
        )
        alert = _alert_with_routine(alert_id)
        if alert:
            created.append(alert)
    return created


def start_scheduler() -> None:
    """Start the 60-second overdue-routine check (safe to call twice)."""
    if scheduler.running:
        return
    scheduler.add_job(
        check_missed_routines,
        trigger="interval",
        seconds=CHECK_INTERVAL_SECONDS,
        id=CHECK_JOB_ID,
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )
    scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
