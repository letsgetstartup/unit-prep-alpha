"""Tests for nutrition logging."""
from __future__ import annotations

from datetime import date, timedelta


def _onboard(client):
    payload = {
        "nickname": "NutriTest",
        "age": 17,
        "track_id": "matkal",
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    return client.post("/api/v1/onboarding", json=payload).json()["user_id"]


def test_log_nutrition(client):
    uid = _onboard(client)
    res = client.post("/api/v1/nutrition/log", json={
        "user_id": uid,
        "log_date": date.today().isoformat(),
        "protein_grams": 120,
        "hydration_ml": 3000,
        "calories": 2500,
    })
    assert res.status_code == 200
    assert res.json()["protein_grams"] == 120


def test_log_nutrition_update_same_day(client):
    uid = _onboard(client)
    today = date.today().isoformat()
    client.post("/api/v1/nutrition/log", json={
        "user_id": uid, "log_date": today, "protein_grams": 100, "hydration_ml": 2000, "calories": 2000,
    })
    res = client.post("/api/v1/nutrition/log", json={
        "user_id": uid, "log_date": today, "protein_grams": 150, "hydration_ml": 3500, "calories": 2800,
    })
    assert res.json()["protein_grams"] == 150


def test_nutrition_history(client):
    uid = _onboard(client)
    for i in range(3):
        client.post("/api/v1/nutrition/log", json={
            "user_id": uid,
            "log_date": (date.today() - timedelta(days=i)).isoformat(),
            "protein_grams": 100 + i * 10,
            "hydration_ml": 2500,
            "calories": 2200,
        })
    res = client.get(f"/api/v1/nutrition/history/{uid}")
    assert res.status_code == 200
    assert len(res.json()) == 3


def test_nutrition_summary(client):
    uid = _onboard(client)
    client.post("/api/v1/nutrition/log", json={
        "user_id": uid, "log_date": date.today().isoformat(),
        "protein_grams": 120, "hydration_ml": 3000, "calories": 2500,
    })
    res = client.get(f"/api/v1/nutrition/summary/{uid}")
    assert res.status_code == 200
    data = res.json()
    assert data["avg_protein"] == 120.0
    assert data["days_logged"] == 1
