"""Tests for enhanced readiness dashboard (trends, milestones)."""
from __future__ import annotations

from datetime import date, timedelta


def _onboard(client, track_id="matkal"):
    payload = {
        "nickname": "TrendTest",
        "age": 17,
        "track_id": track_id,
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    res = client.post("/api/v1/onboarding", json=payload)
    assert res.status_code == 200
    return res.json()["user_id"]


def test_readiness_trends_basic(client):
    uid = _onboard(client)
    res = client.get(f"/api/v1/readiness/{uid}/trends")
    assert res.status_code == 200
    data = res.json()
    assert data["user_id"] == uid
    assert "current" in data
    assert "history" in data
    assert "milestones" in data
    assert isinstance(data["weekly_delta"], (int, float))


def test_readiness_trends_has_milestones(client):
    uid = _onboard(client)
    res = client.get(f"/api/v1/readiness/{uid}/trends")
    data = res.json()
    assert len(data["milestones"]) > 0
    for m in data["milestones"]:
        assert "metric" in m
        assert "label" in m


def test_readiness_trends_snapshot_stored(client):
    uid = _onboard(client)
    client.get(f"/api/v1/readiness/{uid}/trends")
    res2 = client.get(f"/api/v1/readiness/{uid}/trends")
    data = res2.json()
    assert len(data["history"]) >= 1


def test_readiness_trends_user_not_found(client):
    res = client.get("/api/v1/readiness/9999/trends")
    assert res.status_code == 404
