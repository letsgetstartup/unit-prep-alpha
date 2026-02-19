"""Tests for push notification endpoints."""
from __future__ import annotations

from datetime import date, timedelta


def _onboard(client):
    payload = {
        "nickname": "PushTest",
        "age": 17,
        "track_id": "matkal",
        "target_date": (date.today() + timedelta(days=90)).isoformat(),
        "constraints": ["none"],
        "baseline": {"run_3k_seconds": 780, "pushups_max": 35, "pullups_max": 6, "crawl_30m_seconds": 35},
    }
    return client.post("/api/v1/onboarding", json=payload).json()["user_id"]


def test_get_vapid_key(client):
    res = client.get("/api/v1/push/vapid-public-key")
    assert res.status_code == 200
    assert "public_key" in res.json()


def test_subscribe_and_list(client):
    uid = _onboard(client)
    res = client.post("/api/v1/push/subscribe", json={
        "user_id": uid,
        "endpoint": "https://push.example.com/send/abc123",
        "keys": {"p256dh": "test_key", "auth": "test_auth"},
    })
    assert res.status_code == 200

    subs = client.get(f"/api/v1/push/subscriptions/{uid}").json()
    assert len(subs) == 1
    assert subs[0]["endpoint"] == "https://push.example.com/send/abc123"


def test_unsubscribe(client):
    uid = _onboard(client)
    endpoint = "https://push.example.com/send/to-remove"
    client.post("/api/v1/push/subscribe", json={
        "user_id": uid,
        "endpoint": endpoint,
        "keys": {"p256dh": "k", "auth": "a"},
    })

    res = client.delete(f"/api/v1/push/unsubscribe?endpoint={endpoint}")
    assert res.status_code == 200

    subs = client.get(f"/api/v1/push/subscriptions/{uid}").json()
    assert len(subs) == 0


def test_send_push_no_vapid(client):
    uid = _onboard(client)
    client.post("/api/v1/push/subscribe", json={
        "user_id": uid,
        "endpoint": "https://push.example.com/send/test",
        "keys": {"p256dh": "k", "auth": "a"},
    })
    res = client.post("/api/v1/push/send", json={
        "user_id": uid,
        "title": "Test",
        "body": "Hello",
    })
    assert res.status_code == 501


def test_send_push_no_subscriptions(client):
    uid = _onboard(client)
    res = client.post("/api/v1/push/send", json={
        "user_id": uid,
        "title": "Test",
        "body": "Hello",
    })
    # 501 because VAPID keys are not configured in test env
    assert res.status_code in (404, 501)
