"""Mimir backend: caregiver dashboard routes.

GET   /api/caregiver/summary      adherence stats + routines + active alerts
PATCH /api/alerts/{id}/resolve    mark an alert handled
POST  /api/demo/advance-time      shift the demo clock +30 min and re-check
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database import fetch_all, fetch_one, update
from scheduler import advance_time, check_missed_routines, now

router = APIRouter(tags=["caregiver"])

ALERT_SELECT = """
SELECT a.*, r.title AS routine_title, r.time_of_day
FROM alerts a
LEFT JOIN routines r ON r.id = a.routine_id
"""


class AdvanceTimeRequest(BaseModel):
    minutes: int = Field(default=30, ge=1, le=720)


def _get_alert(alert_id: int) -> dict:
    alert = fetch_one(f"{ALERT_SELECT} WHERE a.id = ?", (alert_id,))
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.get("/api/caregiver/summary")
def caregiver_summary():
    """Everything the dashboard needs in one call."""
    routines = fetch_all("SELECT * FROM routines ORDER BY time_of_day, id")
    alerts = fetch_all(f"{ALERT_SELECT} WHERE a.is_resolved = 0 ORDER BY a.id DESC")

    total = len(routines)
    done = sum(1 for r in routines if r["status"] == "done")
    missed = sum(1 for r in routines if r["status"] == "missed")
    pending = sum(1 for r in routines if r["status"] == "pending")

    return {
        "date": now().date().isoformat(),
        "demo_now": now().isoformat(timespec="seconds"),
        "adherence": {
            "total": total,
            "done": done,
            "pending": pending,
            "missed": missed,
            "percent": round(done / total * 100, 1) if total else 0.0,
        },
        "routines": routines,
        "alerts": alerts,
        "active_alert_count": len(alerts),
    }


@router.patch("/api/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: int):
    """Mark an alert resolved; returns the updated alert."""
    _get_alert(alert_id)
    update("UPDATE alerts SET is_resolved = 1 WHERE id = ?", (alert_id,))
    return _get_alert(alert_id)


@router.post("/api/demo/advance-time")
def advance_demo_time(payload: AdvanceTimeRequest | None = None):
    """Jump the demo clock forward (default +30 min) and run the check immediately."""
    minutes = payload.minutes if payload else 30
    demo_now = advance_time(minutes)
    new_alerts = check_missed_routines()
    return {
        "advanced_minutes": minutes,
        "demo_now": demo_now.isoformat(timespec="seconds"),
        "new_alert_count": len(new_alerts),
        "new_alerts": new_alerts,
    }
