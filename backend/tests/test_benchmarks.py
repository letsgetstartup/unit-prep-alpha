"""Tests for benchmark tracking."""
from __future__ import annotations

from datetime import date, timedelta

from app.domain.benchmarks import classify_tier, compute_progress


def _onboard(client, track_id="matkal"):
    payload = {
        "nickname": "BenchTester",
        "age": 17,
        "track_id": track_id,
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    res = client.post("/api/v1/onboarding", json=payload)
    assert res.status_code == 200
    return res.json()["user_id"]


# --- Tier classification ---

def test_classify_run_elite():
    assert classify_tier("run_3k_seconds", 670) == "elite"


def test_classify_run_solid():
    assert classify_tier("run_3k_seconds", 710) == "solid"


def test_classify_run_starter():
    assert classify_tier("run_3k_seconds", 790) == "starter"


def test_classify_pushups_elite():
    assert classify_tier("pushups_max", 85) == "elite"


def test_classify_pushups_sub_starter():
    assert classify_tier("pushups_max", 20) == "sub-starter"


# --- Progress computation ---

def test_progress_improvement():
    baseline = {"run_3k_seconds": 810, "pushups_max": 35, "pullups_max": 6}
    current = {"run_3k_seconds": 750, "pushups_max": 50, "pullups_max": 10}
    progress = compute_progress(baseline, current)
    assert progress["run_3k_seconds"]["improved"] is True
    assert progress["pushups_max"]["improved"] is True


# --- API endpoints ---

def test_record_benchmark(client):
    uid = _onboard(client)
    res = client.post("/api/v1/benchmarks", json={
        "user_id": uid,
        "test_date": date.today().isoformat(),
        "metrics": {"run_3k_seconds": 750, "pushups_max": 45, "pullups_max": 10, "crawl_30m_seconds": 30},
    })
    assert res.status_code == 200
    data = res.json()
    assert data["user_id"] == uid
    assert "tiers" in data


def test_get_benchmark_history(client):
    uid = _onboard(client)
    client.post("/api/v1/benchmarks", json={
        "user_id": uid,
        "test_date": (date.today() - timedelta(days=14)).isoformat(),
        "metrics": {"run_3k_seconds": 770, "pushups_max": 40, "pullups_max": 8, "crawl_30m_seconds": 32},
    })
    client.post("/api/v1/benchmarks", json={
        "user_id": uid,
        "test_date": date.today().isoformat(),
        "metrics": {"run_3k_seconds": 730, "pushups_max": 50, "pullups_max": 11, "crawl_30m_seconds": 28},
    })
    res = client.get(f"/api/v1/benchmarks/{uid}")
    assert res.status_code == 200
    data = res.json()
    assert len(data["tests"]) == 2
    assert data["progress"] is not None
    assert data["progress"]["run_3k_seconds"]["improved"] is True


def test_benchmark_tiers_endpoint(client):
    res = client.get("/api/v1/benchmark-tiers")
    assert res.status_code == 200
    tiers = res.json()["tiers"]
    assert "run_3k_seconds" in tiers
    assert "pushups_max" in tiers


def test_benchmark_user_not_found(client):
    res = client.get("/api/v1/benchmarks/9999")
    assert res.status_code == 404
