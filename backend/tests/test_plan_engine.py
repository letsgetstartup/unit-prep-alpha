"""Tests for the adaptive plan engine."""
from __future__ import annotations

from datetime import date, timedelta


def _onboard(client, track_id="matkal", constraints=None):
    payload = {
        "nickname": "PlanTester",
        "age": 17,
        "track_id": track_id,
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": constraints or ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    res = client.post("/api/v1/onboarding", json=payload)
    assert res.status_code == 200
    return res.json()["user_id"]


def test_weekly_plan_structure(client):
    uid = _onboard(client)
    res = client.get(f"/api/v1/plan/{uid}/week")
    assert res.status_code == 200
    data = res.json()
    assert data["user_id"] == uid
    assert len(data["days"]) == 7
    assert data["phase_name"] in ("Foundation", "Power", "Peak", "Simulation + Taper")


def test_weekly_plan_has_blocks(client):
    uid = _onboard(client)
    res = client.get(f"/api/v1/plan/{uid}/week")
    data = res.json()
    for day in data["days"]:
        assert len(day["blocks"]) >= 1
        for block in day["blocks"]:
            assert "name" in block
            assert "category" in block
            assert block["duration_minutes"] > 0


def test_weekly_plan_all_tracks(client):
    for track in ("matkal", "shayetet13", "hovlim", "yom_sayerot"):
        uid = _onboard(client, track_id=track)
        res = client.get(f"/api/v1/plan/{uid}/week")
        assert res.status_code == 200
        assert len(res.json()["days"]) == 7


def test_weekly_plan_pool_unavailable(client):
    uid = _onboard(client, track_id="shayetet13", constraints=["pool_unavailable"])
    res = client.get(f"/api/v1/plan/{uid}/week")
    data = res.json()
    assert "pool" in data["adjustments"][0].lower() if data["adjustments"] else True
    for day in data["days"]:
        assert day["workout_type"] != "swim"


def test_weekly_plan_with_pain_deload(client):
    uid = _onboard(client)
    for _ in range(3):
        client.post("/api/v1/session", json={
            "user_id": uid,
            "workout_type": "Run intervals",
            "duration_minutes": 30,
            "rpe": 7,
            "pain_flag": True,
        })
    res = client.get(f"/api/v1/plan/{uid}/week")
    data = res.json()
    assert any("deload" in a.lower() for a in data["adjustments"])


def test_weekly_plan_user_not_found(client):
    res = client.get("/api/v1/plan/9999/week")
    assert res.status_code == 404
