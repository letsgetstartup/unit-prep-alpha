"""Tests for coach mode."""
from __future__ import annotations

from datetime import date, timedelta


def _onboard(client, nickname="Coach"):
    payload = {
        "nickname": nickname,
        "age": 20,
        "track_id": "matkal",
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    return client.post("/api/v1/onboarding", json=payload).json()["user_id"]


def test_create_coach_link(client):
    coach_id = _onboard(client, "Coach")
    athlete_id = _onboard(client, "Athlete")
    res = client.post("/api/v1/coach/link", json={
        "coach_user_id": coach_id,
        "athlete_user_id": athlete_id,
    })
    assert res.status_code == 200
    assert res.json()["status"] == "active"


def test_cannot_link_to_self(client):
    uid = _onboard(client)
    res = client.post("/api/v1/coach/link", json={
        "coach_user_id": uid,
        "athlete_user_id": uid,
    })
    assert res.status_code == 400


def test_get_athletes(client):
    coach_id = _onboard(client, "Coach2")
    athlete_id = _onboard(client, "Athlete2")
    client.post("/api/v1/coach/link", json={
        "coach_user_id": coach_id,
        "athlete_user_id": athlete_id,
    })
    res = client.get(f"/api/v1/coach/athletes/{coach_id}")
    assert res.status_code == 200
    athletes = res.json()
    assert len(athletes) == 1
    assert athletes[0]["user_id"] == athlete_id


def test_remove_link(client):
    coach_id = _onboard(client, "Coach3")
    athlete_id = _onboard(client, "Athlete3")
    link = client.post("/api/v1/coach/link", json={
        "coach_user_id": coach_id,
        "athlete_user_id": athlete_id,
    }).json()
    client.delete(f"/api/v1/coach/link/{link['id']}")
    athletes = client.get(f"/api/v1/coach/athletes/{coach_id}").json()
    assert len(athletes) == 0
