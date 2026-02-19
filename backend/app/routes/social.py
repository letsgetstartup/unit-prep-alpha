"""Social features: leaderboard, cohort comparison, and challenges."""
from __future__ import annotations

import json
from contextlib import closing

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.db import get_conn, utcnow_iso

router = APIRouter(prefix="/api/v1/social", tags=["social"])


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: int
    nickname: str
    track_id: str
    readiness_score: float
    streak_days: int
    total_xp: int


class LeaderboardResponse(BaseModel):
    track_id: str | None
    entries: list[LeaderboardEntry]
    total_users: int


@router.post("/leaderboard/refresh")
def refresh_leaderboard():
    """Refresh the leaderboard cache from current user data."""
    with closing(get_conn()) as conn:
        users = conn.execute("SELECT id, nickname, track_id FROM users").fetchall()
        now = utcnow_iso()
        for user in users:
            uid = user["id"]
            snap = conn.execute(
                "SELECT total_score FROM readiness_snapshots WHERE user_id=? ORDER BY snapshot_date DESC LIMIT 1",
                (uid,),
            ).fetchone()
            streak = conn.execute("SELECT current_streak, total_xp FROM streaks WHERE user_id=?", (uid,)).fetchone()

            score = snap["total_score"] if snap else 0.0
            streak_days = streak["current_streak"] if streak else 0
            xp = streak["total_xp"] if streak else 0

            conn.execute(
                """INSERT INTO leaderboard_cache(user_id, nickname, track_id, readiness_score, streak_days, total_xp, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    readiness_score=excluded.readiness_score,
                    streak_days=excluded.streak_days,
                    total_xp=excluded.total_xp,
                    updated_at=excluded.updated_at""",
                (uid, user["nickname"], user["track_id"], score, streak_days, xp, now),
            )
        conn.commit()
    return {"status": "refreshed", "users": len(users)}


@router.get("/leaderboard", response_model=LeaderboardResponse)
def get_leaderboard(
    track_id: str | None = Query(default=None),
    sort_by: str = Query(default="readiness_score", pattern="^(readiness_score|total_xp|streak_days)$"),
    limit: int = Query(default=50, ge=1, le=200),
) -> LeaderboardResponse:
    """Get leaderboard entries, optionally filtered by track."""
    with closing(get_conn()) as conn:
        query = "SELECT * FROM leaderboard_cache"
        params: list = []
        if track_id:
            query += " WHERE track_id=?"
            params.append(track_id)
        query += f" ORDER BY {sort_by} DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(query, params).fetchall()

        count_query = "SELECT COUNT(*) as c FROM leaderboard_cache"
        if track_id:
            count_query += " WHERE track_id=?"
            total = conn.execute(count_query, [track_id]).fetchone()["c"]
        else:
            total = conn.execute(count_query).fetchone()["c"]

    entries = [
        LeaderboardEntry(
            rank=i + 1,
            user_id=r["user_id"],
            nickname=r["nickname"],
            track_id=r["track_id"],
            readiness_score=r["readiness_score"],
            streak_days=r["streak_days"],
            total_xp=r["total_xp"],
        )
        for i, r in enumerate(rows)
    ]
    return LeaderboardResponse(track_id=track_id, entries=entries, total_users=total)


@router.get("/online-count")
def online_count():
    """Placeholder for 'candidates online now' indicator."""
    with closing(get_conn()) as conn:
        count = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
    return {"active_candidates": count, "note": "Approximate active users"}
