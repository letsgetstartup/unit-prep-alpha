"""Tests for taper, cognitive drills, and water safety logic."""
from __future__ import annotations

from datetime import date, timedelta

from app.domain.taper import (
    COGNITIVE_DRILLS,
    compute_taper_factor,
    get_cognitive_drill,
    get_taper_adjustments,
    get_water_safety_warnings,
    is_pr_locked,
    is_taper_period,
)


# --- Taper logic ---

def test_taper_factor_normal_phase():
    assert compute_taper_factor(50) == 1.0


def test_taper_factor_taper_phase():
    factor = compute_taper_factor(85)
    assert 0.4 <= factor <= 0.6


def test_taper_factor_last_day():
    factor = compute_taper_factor(90)
    assert factor == 0.4


def test_is_taper_period():
    assert not is_taper_period(80)
    assert is_taper_period(84)
    assert is_taper_period(90)


def test_pr_locked_yom_sayerot():
    assert not is_pr_locked(80, "yom_sayerot")
    assert is_pr_locked(85, "yom_sayerot")


def test_pr_not_locked_other_tracks():
    assert not is_pr_locked(85, "matkal")
    assert not is_pr_locked(85, "shayetet13")


def test_taper_adjustments():
    adj = get_taper_adjustments(85, "yom_sayerot")
    assert len(adj) > 0
    assert any("taper" in a.lower() for a in adj)


def test_taper_adjustments_not_in_taper():
    adj = get_taper_adjustments(50, "yom_sayerot")
    assert len(adj) == 0


# --- Cognitive drills ---

def test_cognitive_drill_cycles():
    drill0 = get_cognitive_drill(0)
    drill1 = get_cognitive_drill(1)
    assert drill0["id"] != drill1["id"]


def test_cognitive_drill_wraps():
    drill = get_cognitive_drill(len(COGNITIVE_DRILLS))
    assert drill["id"] == COGNITIVE_DRILLS[0]["id"]


def test_cognitive_drill_has_fields():
    drill = get_cognitive_drill(0)
    assert "name" in drill
    assert "description" in drill
    assert "tasks" in drill
    assert "time_limit_seconds" in drill


# --- Water safety ---

def test_water_safety_swim():
    warnings = get_water_safety_warnings("Pool: Technique + Aerobic Swim")
    assert len(warnings) > 0
    assert any("supervisor" in w.lower() for w in warnings)


def test_water_safety_no_swim():
    warnings = get_water_safety_warnings("Tempo Run")
    assert len(warnings) == 0


# --- API endpoints ---

def _onboard(client, track_id="matkal"):
    payload = {
        "nickname": "TaperTest",
        "age": 17,
        "track_id": track_id,
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    res = client.post("/api/v1/onboarding", json=payload)
    assert res.status_code == 200
    return res.json()["user_id"]


def test_cognitive_drill_endpoint(client):
    uid = _onboard(client, track_id="hovlim")
    res = client.get(f"/api/v1/cognitive-drill/{uid}")
    assert res.status_code == 200
    data = res.json()
    assert data["is_hovlim"] is True
    assert "drill" in data


def test_taper_status_endpoint(client):
    uid = _onboard(client, track_id="yom_sayerot")
    res = client.get(f"/api/v1/taper-status/{uid}")
    assert res.status_code == 200
    data = res.json()
    assert "is_taper" in data
    assert "pr_locked" in data


def test_water_safety_endpoint(client):
    res = client.get("/api/v1/water-safety/Pool swim training")
    assert res.status_code == 200
    data = res.json()
    assert len(data["warnings"]) > 0


def test_hovlim_plan_has_cognitive_blocks(client):
    uid = _onboard(client, track_id="hovlim")
    res = client.get(f"/api/v1/plan/{uid}/week")
    data = res.json()
    has_cognitive = False
    for day in data["days"]:
        for block in day["blocks"]:
            if "cognitive" in block["name"].lower():
                has_cognitive = True
    assert has_cognitive


def test_shayetet_plan_has_water_safety(client):
    uid = _onboard(client, track_id="shayetet13")
    res = client.get(f"/api/v1/plan/{uid}/week")
    data = res.json()
    has_safety = False
    for day in data["days"]:
        if any("water safety" in n.upper() or "supervisor" in n.lower() for n in day["safety_notes"]):
            has_safety = True
    assert has_safety
