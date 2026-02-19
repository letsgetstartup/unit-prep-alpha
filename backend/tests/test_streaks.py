"""Tests for streaks, XP, and motivation tracking."""
from __future__ import annotations

from datetime import date, timedelta


def _onboard(client):
    payload = {
        "nickname": "StreakTest",
        "age": 17,
        "track_id": "matkal",
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    return client.post("/api/v1/onboarding", json=payload).json()["user_id"]


def test_get_streaks_new_user(client):
    uid = _onboard(client)
    res = client.get(f"/api/v1/streaks/{uid}")
    assert res.status_code == 200
    data = res.json()
    assert data["current_streak"] == 0
    assert data["total_xp"] == 0


def test_record_activity_creates_streak(client):
    uid = _onboard(client)
    res = client.post(f"/api/v1/streaks/{uid}/activity")
    assert res.status_code == 200
    data = res.json()
    assert data["current_streak"] == 1
    assert data["xp_earned"] > 0


def test_record_activity_same_day_no_double_xp(client):
    uid = _onboard(client)
    client.post(f"/api/v1/streaks/{uid}/activity")
    res = client.post(f"/api/v1/streaks/{uid}/activity")
    assert res.json()["xp_earned"] == 0


def test_weekly_compliance(client):
    uid = _onboard(client)
    for _ in range(3):
        client.post("/api/v1/session", json={
            "user_id": uid,
            "workout_type": "Run test",
            "duration_minutes": 30,
            "rpe": 6,
        })
    res = client.get(f"/api/v1/compliance/{uid}")
    assert res.status_code == 200
    data = res.json()
    assert data["sessions_this_week"] == 3
    assert data["session_compliance"] == 60.0
