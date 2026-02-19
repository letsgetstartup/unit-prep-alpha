from __future__ import annotations

from datetime import date, timedelta


def _onboard(client, track_id: str = "matkal", **overrides):
    payload = {
        "nickname": "Tester",
        "age": 17,
        "track_id": track_id,
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {
            "run_3k_seconds": 780,
            "pushups_max": 35,
            "pullups_max": 6,
            "crawl_30m_seconds": 35,
        },
    }
    payload.update(overrides)
    res = client.post("/api/v1/onboarding", json=payload)
    assert res.status_code == 200
    return res.json()["user_id"]


# --- Onboarding ---


def test_onboarding_creates_user_and_checklist(client):
    user_id = _onboard(client)

    user_res = client.get(f"/api/v1/user/{user_id}")
    assert user_res.status_code == 200
    assert user_res.json()["id"] == user_id

    checklist_res = client.get(f"/api/v1/checklist/{user_id}")
    assert checklist_res.status_code == 200
    assert checklist_res.json()["sleep_done"] is False


def test_onboarding_invalid_track(client):
    res = client.post("/api/v1/onboarding", json={
        "nickname": "Tester",
        "age": 17,
        "track_id": "nonexistent",
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6},
    })
    assert res.status_code == 400
    assert "Unknown track" in res.json()["detail"]


def test_onboarding_validation_age_too_low(client):
    res = client.post("/api/v1/onboarding", json={
        "nickname": "Young",
        "age": 10,
        "track_id": "matkal",
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": [],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6},
    })
    assert res.status_code == 422


def test_onboarding_all_tracks(client):
    for track in ("matkal", "shayetet13", "hovlim", "yom_sayerot"):
        uid = _onboard(client, track_id=track)
        assert uid > 0


# --- User CRUD ---


def test_get_user_not_found(client):
    res = client.get("/api/v1/user/9999")
    assert res.status_code == 404


def test_delete_user(client):
    uid = _onboard(client)
    res = client.delete(f"/api/v1/user/{uid}")
    assert res.status_code == 200
    assert res.json()["status"] == "deleted"
    assert client.get(f"/api/v1/user/{uid}").status_code == 404


# --- Checklist ---


def test_checklist_update_and_read(client):
    uid = _onboard(client)
    res = client.post("/api/v1/checklist", json={
        "user_id": uid,
        "sleep_done": True,
        "hydration_done": True,
        "mobility_done": False,
        "nutrition_done": True,
    })
    assert res.status_code == 200

    cl = client.get(f"/api/v1/checklist/{uid}").json()
    assert cl["sleep_done"] is True
    assert cl["mobility_done"] is False


def test_checklist_user_not_found(client):
    res = client.post("/api/v1/checklist", json={
        "user_id": 9999,
        "sleep_done": True,
        "hydration_done": True,
        "mobility_done": True,
        "nutrition_done": True,
    })
    assert res.status_code == 404


# --- Session logging ---


def test_log_session_success(client):
    uid = _onboard(client)
    res = client.post("/api/v1/session", json={
        "user_id": uid,
        "workout_type": "Tempo run",
        "duration_minutes": 30,
        "rpe": 6,
        "pain_flag": False,
    })
    assert res.status_code == 200
    assert res.json()["status"] == "logged"


def test_log_session_disallowed_workout(client):
    uid = _onboard(client)
    res = client.post("/api/v1/session", json={
        "user_id": uid,
        "workout_type": "Underwater challenge drill",
        "duration_minutes": 20,
        "rpe": 5,
    })
    assert res.status_code == 400
    assert "water safety" in res.json()["detail"].lower()


def test_log_session_user_not_found(client):
    res = client.post("/api/v1/session", json={
        "user_id": 9999,
        "workout_type": "Run intervals",
        "duration_minutes": 30,
        "rpe": 7,
    })
    assert res.status_code == 404


# --- Mission ---


def test_mission_day_bounds(client):
    uid = _onboard(client)
    res = client.get(f"/api/v1/mission/{uid}")
    assert res.status_code == 200
    day = res.json()["day"]
    assert 1 <= day <= 90


def test_mission_user_not_found(client):
    res = client.get("/api/v1/mission/9999")
    assert res.status_code == 404


# --- Readiness ---


def test_readiness_structure_for_new_user(client):
    uid = _onboard(client, track_id="yom_sayerot")
    res = client.get(f"/api/v1/readiness/{uid}")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data["score"], (int, float))
    assert "subscores" in data
    assert "recommended_intensity" in data


def test_readiness_user_not_found(client):
    res = client.get("/api/v1/readiness/9999")
    assert res.status_code == 404


# --- Plan ---


def test_plan_returns_phases(client):
    uid = _onboard(client)
    res = client.get(f"/api/v1/plan/{uid}")
    assert res.status_code == 200
    data = res.json()
    assert data["days"] == 90
    assert len(data["phases"]) == 4
    assert data["track"] == "Sayeret Matkal"


def test_plan_user_not_found(client):
    res = client.get("/api/v1/plan/9999")
    assert res.status_code == 404


# --- Health ---


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
