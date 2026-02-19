"""Tests for authentication endpoints."""
from __future__ import annotations

from datetime import date, timedelta


def _onboard(client, age: int = 17):
    payload = {
        "nickname": "AuthTester",
        "age": age,
        "track_id": "matkal",
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    res = client.post("/api/v1/onboarding", json=payload)
    assert res.status_code == 200
    return res.json()["user_id"]


def test_register_and_login(client):
    uid = _onboard(client)
    res = client.post("/api/v1/auth/register", json={
        "user_id": uid,
        "email": "test@example.com",
        "password": "securepass123",
        "parental_consent": True,
    })
    assert res.status_code == 200
    tokens = res.json()
    assert "access_token" in tokens
    assert tokens["user_id"] == uid

    login_res = client.post("/api/v1/auth/login", json={
        "email": "test@example.com",
        "password": "securepass123",
    })
    assert login_res.status_code == 200
    assert login_res.json()["user_id"] == uid


def test_register_requires_consent_for_minor(client):
    uid = _onboard(client, age=17)
    res = client.post("/api/v1/auth/register", json={
        "user_id": uid,
        "email": "minor@example.com",
        "password": "securepass123",
        "parental_consent": False,
    })
    assert res.status_code == 400
    assert "consent" in res.json()["detail"].lower()


def test_register_no_consent_needed_for_adult(client):
    uid = _onboard(client, age=19)
    res = client.post("/api/v1/auth/register", json={
        "user_id": uid,
        "email": "adult@example.com",
        "password": "securepass123",
        "parental_consent": False,
    })
    assert res.status_code == 200


def test_login_wrong_password(client):
    uid = _onboard(client)
    client.post("/api/v1/auth/register", json={
        "user_id": uid,
        "email": "wrong@example.com",
        "password": "securepass123",
        "parental_consent": True,
    })
    res = client.post("/api/v1/auth/login", json={
        "email": "wrong@example.com",
        "password": "badpassword!",
    })
    assert res.status_code == 401


def test_refresh_token(client):
    uid = _onboard(client)
    reg = client.post("/api/v1/auth/register", json={
        "user_id": uid,
        "email": "refresh@example.com",
        "password": "securepass123",
        "parental_consent": True,
    })
    refresh_token = reg.json()["refresh_token"]

    res = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert res.status_code == 200
    assert "access_token" in res.json()


def test_me_endpoint(client):
    uid = _onboard(client)
    reg = client.post("/api/v1/auth/register", json={
        "user_id": uid,
        "email": "me@example.com",
        "password": "securepass123",
        "parental_consent": True,
    })
    token = reg.json()["access_token"]
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["user_id"] == uid


def test_me_without_token(client):
    res = client.get("/api/v1/auth/me")
    assert res.status_code == 401


def test_duplicate_email(client):
    uid1 = _onboard(client)
    uid2 = _onboard(client)
    client.post("/api/v1/auth/register", json={
        "user_id": uid1,
        "email": "dupe@example.com",
        "password": "securepass123",
        "parental_consent": True,
    })
    res = client.post("/api/v1/auth/register", json={
        "user_id": uid2,
        "email": "dupe@example.com",
        "password": "securepass123",
        "parental_consent": True,
    })
    assert res.status_code == 409
