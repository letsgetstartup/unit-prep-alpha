"""Tests for analytics event logging."""
from __future__ import annotations

from datetime import date, timedelta


def _onboard(client):
    payload = {
        "nickname": "EventTest",
        "age": 17,
        "track_id": "matkal",
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    return client.post("/api/v1/onboarding", json=payload).json()["user_id"]


def test_log_single_event(client):
    uid = _onboard(client)
    res = client.post("/api/v1/events", json={
        "user_id": uid,
        "event_name": "mission_viewed",
        "properties": {"day": 1},
    })
    assert res.status_code == 200


def test_log_batch_events(client):
    uid = _onboard(client)
    res = client.post("/api/v1/events/batch", json={
        "events": [
            {"user_id": uid, "event_name": "onboarding_started"},
            {"user_id": uid, "event_name": "onboarding_completed"},
            {"user_id": uid, "event_name": "track_selected", "properties": {"track": "matkal"}},
        ],
    })
    assert res.status_code == 200
    assert res.json()["count"] == 3


def test_get_user_events(client):
    uid = _onboard(client)
    client.post("/api/v1/events", json={"user_id": uid, "event_name": "mission_viewed"})
    client.post("/api/v1/events", json={"user_id": uid, "event_name": "readiness_viewed"})

    res = client.get(f"/api/v1/events/{uid}")
    assert res.status_code == 200
    assert len(res.json()) == 2


def test_get_user_events_filtered(client):
    uid = _onboard(client)
    client.post("/api/v1/events", json={"user_id": uid, "event_name": "mission_viewed"})
    client.post("/api/v1/events", json={"user_id": uid, "event_name": "readiness_viewed"})

    res = client.get(f"/api/v1/events/{uid}?event_name=mission_viewed")
    assert res.status_code == 200
    assert len(res.json()) == 1


def test_events_summary(client):
    uid = _onboard(client)
    for _ in range(3):
        client.post("/api/v1/events", json={"user_id": uid, "event_name": "mission_viewed"})
    client.post("/api/v1/events", json={"user_id": uid, "event_name": "readiness_viewed"})

    res = client.get(f"/api/v1/events-summary/{uid}")
    assert res.status_code == 200
    data = res.json()
    assert any(e["event_name"] == "mission_viewed" and e["count"] == 3 for e in data)
