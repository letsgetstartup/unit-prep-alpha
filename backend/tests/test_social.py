"""Tests for social/leaderboard features."""
from __future__ import annotations

from datetime import date, timedelta


def _onboard(client, nickname="Social", track_id="matkal"):
    payload = {
        "nickname": nickname,
        "age": 17,
        "track_id": track_id,
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    return client.post("/api/v1/onboarding", json=payload).json()["user_id"]


def test_leaderboard_empty(client):
    res = client.get("/api/v1/social/leaderboard")
    assert res.status_code == 200
    assert res.json()["entries"] == []


def test_leaderboard_with_users(client):
    _onboard(client, nickname="Alpha")
    _onboard(client, nickname="Beta")
    client.post("/api/v1/social/leaderboard/refresh")
    res = client.get("/api/v1/social/leaderboard")
    assert res.status_code == 200
    assert len(res.json()["entries"]) == 2


def test_leaderboard_filter_by_track(client):
    _onboard(client, nickname="M1", track_id="matkal")
    _onboard(client, nickname="S1", track_id="shayetet13")
    client.post("/api/v1/social/leaderboard/refresh")
    res = client.get("/api/v1/social/leaderboard?track_id=matkal")
    data = res.json()
    assert all(e["track_id"] == "matkal" for e in data["entries"])


def test_online_count(client):
    _onboard(client)
    res = client.get("/api/v1/social/online-count")
    assert res.status_code == 200
    assert res.json()["active_candidates"] >= 1
