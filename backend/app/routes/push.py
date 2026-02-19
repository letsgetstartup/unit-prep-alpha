"""Push notification subscription and sending endpoints."""
from __future__ import annotations

import json
from contextlib import closing

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.config import VAPID_CLAIMS_EMAIL, VAPID_PRIVATE_KEY, VAPID_PUBLIC_KEY
from app.db import get_conn, utcnow_iso

router = APIRouter(prefix="/api/v1/push", tags=["push"])


class SubscribePayload(BaseModel):
    user_id: int
    endpoint: str = Field(..., min_length=10)
    keys: dict


class PushMessagePayload(BaseModel):
    user_id: int
    title: str = Field(..., min_length=1, max_length=100)
    body: str = Field(..., min_length=1, max_length=500)
    url: str = "/"


@router.get("/vapid-public-key")
def get_vapid_key():
    """Return the VAPID public key for client-side subscription."""
    return {"public_key": VAPID_PUBLIC_KEY}


@router.post("/subscribe")
def subscribe(payload: SubscribePayload):
    """Subscribe a user for push notifications."""
    with closing(get_conn()) as conn:
        existing = conn.execute(
            "SELECT id FROM push_subscriptions WHERE endpoint=?",
            (payload.endpoint,),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE push_subscriptions SET user_id=?, keys_json=? WHERE id=?",
                (payload.user_id, json.dumps(payload.keys), existing["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO push_subscriptions(user_id, endpoint, keys_json, created_at) VALUES (?, ?, ?, ?)",
                (payload.user_id, payload.endpoint, json.dumps(payload.keys), utcnow_iso()),
            )
        conn.commit()
    return {"status": "subscribed"}


@router.delete("/unsubscribe")
def unsubscribe(endpoint: str):
    """Remove a push subscription."""
    with closing(get_conn()) as conn:
        conn.execute("DELETE FROM push_subscriptions WHERE endpoint=?", (endpoint,))
        conn.commit()
    return {"status": "unsubscribed"}


@router.post("/send")
def send_push(payload: PushMessagePayload):
    """Send a push notification to a user. Requires VAPID keys configured."""
    if not VAPID_PRIVATE_KEY:
        raise HTTPException(status_code=501, detail="Push notifications not configured (VAPID keys missing)")

    with closing(get_conn()) as conn:
        subs = conn.execute(
            "SELECT endpoint, keys_json FROM push_subscriptions WHERE user_id=?",
            (payload.user_id,),
        ).fetchall()

    if not subs:
        raise HTTPException(status_code=404, detail="No push subscriptions found for user")

    sent_count = 0
    errors = []
    for sub in subs:
        try:
            from pywebpush import webpush
            subscription_info = {
                "endpoint": sub["endpoint"],
                "keys": json.loads(sub["keys_json"]),
            }
            webpush(
                subscription_info=subscription_info,
                data=json.dumps({
                    "title": payload.title,
                    "body": payload.body,
                    "url": payload.url,
                }),
                vapid_private_key=VAPID_PRIVATE_KEY,
                vapid_claims={"sub": VAPID_CLAIMS_EMAIL},
            )
            sent_count += 1
        except Exception as e:
            errors.append(str(e))

    return {"sent": sent_count, "errors": len(errors)}


@router.get("/subscriptions/{user_id}")
def list_subscriptions(user_id: int):
    """List push subscriptions for a user."""
    with closing(get_conn()) as conn:
        rows = conn.execute(
            "SELECT id, endpoint, created_at FROM push_subscriptions WHERE user_id=?",
            (user_id,),
        ).fetchall()
    return [{"id": r["id"], "endpoint": r["endpoint"], "created_at": r["created_at"]} for r in rows]
