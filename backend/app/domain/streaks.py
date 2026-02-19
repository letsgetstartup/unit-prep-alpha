"""Streaks, XP, and motivation tracking logic."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta, timezone

from app.db import get_conn, utcnow_iso

XP_VALUES = {
    "workout_completed": 100,
    "checklist_completed": 25,
    "benchmark_improvement": 200,
    "streak_bonus_7": 150,
    "streak_bonus_14": 300,
    "streak_bonus_30": 750,
}


def update_streak(user_id: int) -> dict:
    """Update user's streak based on today's activity. Returns current streak info."""
    today = datetime.now(timezone.utc).date().isoformat()

    with closing(get_conn()) as conn:
        row = conn.execute("SELECT * FROM streaks WHERE user_id=?", (user_id,)).fetchone()

        if not row:
            conn.execute(
                "INSERT INTO streaks(user_id, current_streak, longest_streak, total_xp, last_activity_date, updated_at) VALUES (?, 1, 1, ?, ?, ?)",
                (user_id, XP_VALUES["workout_completed"], today, utcnow_iso()),
            )
            conn.commit()
            return {"current_streak": 1, "longest_streak": 1, "total_xp": XP_VALUES["workout_completed"], "xp_earned": XP_VALUES["workout_completed"]}

        last_date = row["last_activity_date"]
        current_streak = row["current_streak"]
        longest_streak = row["longest_streak"]
        total_xp = row["total_xp"]

        if last_date == today:
            return {"current_streak": current_streak, "longest_streak": longest_streak, "total_xp": total_xp, "xp_earned": 0}

        yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).date().isoformat()
        xp_earned = XP_VALUES["workout_completed"]

        if last_date == yesterday:
            current_streak += 1
        else:
            current_streak = 1

        if current_streak > longest_streak:
            longest_streak = current_streak

        if current_streak == 7:
            xp_earned += XP_VALUES["streak_bonus_7"]
        elif current_streak == 14:
            xp_earned += XP_VALUES["streak_bonus_14"]
        elif current_streak == 30:
            xp_earned += XP_VALUES["streak_bonus_30"]

        total_xp += xp_earned

        conn.execute(
            "UPDATE streaks SET current_streak=?, longest_streak=?, total_xp=?, last_activity_date=?, updated_at=? WHERE user_id=?",
            (current_streak, longest_streak, total_xp, today, utcnow_iso(), user_id),
        )
        conn.commit()

    return {
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "total_xp": total_xp,
        "xp_earned": xp_earned,
    }


def add_xp(user_id: int, reason: str) -> int:
    """Add XP for a specific action. Returns XP earned."""
    xp = XP_VALUES.get(reason, 0)
    if xp == 0:
        return 0

    with closing(get_conn()) as conn:
        row = conn.execute("SELECT * FROM streaks WHERE user_id=?", (user_id,)).fetchone()
        if row:
            conn.execute(
                "UPDATE streaks SET total_xp = total_xp + ?, updated_at=? WHERE user_id=?",
                (xp, utcnow_iso(), user_id),
            )
        else:
            today = datetime.now(timezone.utc).date().isoformat()
            conn.execute(
                "INSERT INTO streaks(user_id, current_streak, longest_streak, total_xp, last_activity_date, updated_at) VALUES (?, 0, 0, ?, ?, ?)",
                (user_id, xp, today, utcnow_iso()),
            )
        conn.commit()
    return xp


def get_streak_info(user_id: int) -> dict:
    """Get current streak information for a user."""
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT * FROM streaks WHERE user_id=?", (user_id,)).fetchone()
    if not row:
        return {"current_streak": 0, "longest_streak": 0, "total_xp": 0, "last_activity_date": None}
    return {
        "current_streak": row["current_streak"],
        "longest_streak": row["longest_streak"],
        "total_xp": row["total_xp"],
        "last_activity_date": row["last_activity_date"],
    }


def get_weekly_compliance(user_id: int) -> dict:
    """Calculate weekly training compliance (sessions in last 7 days)."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    with closing(get_conn()) as conn:
        sessions = conn.execute(
            "SELECT COUNT(*) as count FROM sessions WHERE user_id=? AND created_at>=?",
            (user_id, cutoff),
        ).fetchone()
        checklist = conn.execute("SELECT * FROM checklist WHERE user_id=?", (user_id,)).fetchone()

    session_count = sessions["count"] if sessions else 0
    target_sessions = 5
    compliance = min(1.0, session_count / target_sessions)

    checklist_score = 0.0
    if checklist:
        checklist_score = sum(bool(checklist[k]) for k in ("sleep_done", "hydration_done", "mobility_done", "nutrition_done")) / 4

    return {
        "sessions_this_week": session_count,
        "target_sessions": target_sessions,
        "session_compliance": round(compliance * 100, 1),
        "checklist_score": round(checklist_score * 100, 1),
        "overall_compliance": round((compliance * 0.7 + checklist_score * 0.3) * 100, 1),
    }
