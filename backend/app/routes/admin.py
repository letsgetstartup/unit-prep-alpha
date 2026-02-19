"""Admin panel endpoints for content management and system overview."""
from __future__ import annotations

from contextlib import closing

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.auth import get_current_user_id
from app.db import get_conn

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


class SystemStatsResponse(BaseModel):
    total_users: int
    total_sessions: int
    total_events: int
    total_exercises: int
    total_workout_templates: int
    active_streaks: int


class UserListItem(BaseModel):
    id: int
    nickname: str
    track_id: str
    created_at: str


@router.get("/stats", response_model=SystemStatsResponse)
def system_stats() -> SystemStatsResponse:
    """Get system-wide statistics for the admin dashboard."""
    with closing(get_conn()) as conn:
        users = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
        sessions = conn.execute("SELECT COUNT(*) as c FROM sessions").fetchone()["c"]
        events = conn.execute("SELECT COUNT(*) as c FROM events").fetchone()["c"]
        exercises = conn.execute("SELECT COUNT(*) as c FROM exercises").fetchone()["c"]
        templates = conn.execute("SELECT COUNT(*) as c FROM workout_templates").fetchone()["c"]
        streaks = conn.execute("SELECT COUNT(*) as c FROM streaks WHERE current_streak > 0").fetchone()["c"]

    return SystemStatsResponse(
        total_users=users,
        total_sessions=sessions,
        total_events=events,
        total_exercises=exercises,
        total_workout_templates=templates,
        active_streaks=streaks,
    )


@router.get("/users", response_model=list[UserListItem])
def list_users() -> list[UserListItem]:
    """List all users (admin view)."""
    with closing(get_conn()) as conn:
        rows = conn.execute("SELECT id, nickname, track_id, created_at FROM users ORDER BY created_at DESC LIMIT 100").fetchall()
    return [
        UserListItem(id=r["id"], nickname=r["nickname"], track_id=r["track_id"], created_at=r["created_at"])
        for r in rows
    ]


@router.get("/track-distribution")
def track_distribution():
    """Get distribution of users across tracks."""
    with closing(get_conn()) as conn:
        rows = conn.execute(
            "SELECT track_id, COUNT(*) as count FROM users GROUP BY track_id ORDER BY count DESC"
        ).fetchall()
    return [{"track_id": r["track_id"], "count": r["count"]} for r in rows]
