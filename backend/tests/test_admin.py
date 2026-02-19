"""Tests for admin panel endpoints."""
from __future__ import annotations

from datetime import date, timedelta


def _onboard(client):
    payload = {
        "nickname": "AdminTest",
        "age": 17,
        "track_id": "matkal",
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    return client.post("/api/v1/onboarding", json=payload).json()["user_id"]


def test_system_stats(client):
    _onboard(client)
    res = client.get("/api/v1/admin/stats")
    assert res.status_code == 200
    data = res.json()
    assert data["total_users"] >= 1
    assert data["total_exercises"] > 0
    assert data["total_workout_templates"] > 0


def test_list_users(client):
    _onboard(client)
    res = client.get("/api/v1/admin/users")
    assert res.status_code == 200
    assert len(res.json()) >= 1


def test_track_distribution(client):
    _onboard(client)
    res = client.get("/api/v1/admin/track-distribution")
    assert res.status_code == 200
    data = res.json()
    assert len(data) >= 1
    assert data[0]["track_id"] == "matkal"
