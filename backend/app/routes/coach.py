"""Coach mode: read-only dashboards for coaches/parents, plan sharing."""
from __future__ import annotations

import json
from contextlib import closing

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.db import get_conn, utcnow_iso

router = APIRouter(prefix="/api/v1/coach", tags=["coach"])


class CoachLinkPayload(BaseModel):
    coach_user_id: int
    athlete_user_id: int


class CoachLinkResponse(BaseModel):
    id: int
    coach_user_id: int
    athlete_user_id: int
    status: str


class AthleteSummary(BaseModel):
    user_id: int
    nickname: str
    track_id: str
    readiness_score: float | None
    current_streak: int
    sessions_this_week: int


@router.post("/link", response_model=CoachLinkResponse)
def create_link(payload: CoachLinkPayload) -> CoachLinkResponse:
    """Request to link a coach to an athlete."""
    if payload.coach_user_id == payload.athlete_user_id:
        raise HTTPException(status_code=400, detail="Cannot link to yourself")

    with closing(get_conn()) as conn:
        for uid in (payload.coach_user_id, payload.athlete_user_id):
            if not conn.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
                raise HTTPException(status_code=404, detail=f"User {uid} not found")

        existing = conn.execute(
            "SELECT id FROM coach_links WHERE coach_user_id=? AND athlete_user_id=?",
            (payload.coach_user_id, payload.athlete_user_id),
        ).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Link already exists")

        row_id = conn.execute(
            "INSERT INTO coach_links(coach_user_id, athlete_user_id, status, created_at) VALUES (?, ?, 'active', ?)",
            (payload.coach_user_id, payload.athlete_user_id, utcnow_iso()),
        ).lastrowid
        conn.commit()

    return CoachLinkResponse(
        id=row_id,
        coach_user_id=payload.coach_user_id,
        athlete_user_id=payload.athlete_user_id,
        status="active",
    )


@router.get("/athletes/{coach_user_id}", response_model=list[AthleteSummary])
def get_athletes(coach_user_id: int) -> list[AthleteSummary]:
    """Get summaries of all athletes linked to a coach (read-only view)."""
    with closing(get_conn()) as conn:
        links = conn.execute(
            "SELECT athlete_user_id FROM coach_links WHERE coach_user_id=? AND status='active'",
            (coach_user_id,),
        ).fetchall()

        summaries = []
        for link in links:
            aid = link["athlete_user_id"]
            user = conn.execute("SELECT * FROM users WHERE id=?", (aid,)).fetchone()
            if not user:
                continue

            snap = conn.execute(
                "SELECT total_score FROM readiness_snapshots WHERE user_id=? ORDER BY snapshot_date DESC LIMIT 1",
                (aid,),
            ).fetchone()

            streak = conn.execute("SELECT current_streak FROM streaks WHERE user_id=?", (aid,)).fetchone()

            from datetime import datetime, timedelta, timezone
            cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
            sessions = conn.execute(
                "SELECT COUNT(*) as c FROM sessions WHERE user_id=? AND created_at>=?",
                (aid, cutoff),
            ).fetchone()

            summaries.append(AthleteSummary(
                user_id=aid,
                nickname=user["nickname"],
                track_id=user["track_id"],
                readiness_score=snap["total_score"] if snap else None,
                current_streak=streak["current_streak"] if streak else 0,
                sessions_this_week=sessions["c"] if sessions else 0,
            ))

    return summaries


@router.delete("/link/{link_id}")
def remove_link(link_id: int):
    """Remove a coach-athlete link."""
    with closing(get_conn()) as conn:
        conn.execute("UPDATE coach_links SET status='removed' WHERE id=?", (link_id,))
        conn.commit()
    return {"status": "removed"}
