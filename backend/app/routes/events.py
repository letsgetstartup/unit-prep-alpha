"""Analytics event logging endpoints."""
from __future__ import annotations

import json
from contextlib import closing
from datetime import datetime, timezone

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.db import get_conn, utcnow_iso

router = APIRouter(prefix="/api/v1", tags=["events"])

VALID_EVENT_NAMES = {
    "onboarding_started",
    "onboarding_completed",
    "track_selected",
    "baseline_entered",
    "mission_viewed",
    "mission_started",
    "mission_completed",
    "workout_block_completed",
    "checklist_item_completed",
    "readiness_viewed",
    "injury_flagged",
    "notification_sent",
    "notification_opened",
    "benchmark_test_completed",
    "page_viewed",
}


class EventPayload(BaseModel):
    user_id: int | None = None
    event_name: str = Field(..., min_length=2, max_length=100)
    properties: dict = Field(default_factory=dict)


class BatchEventPayload(BaseModel):
    events: list[EventPayload] = Field(..., min_length=1, max_length=50)


class EventResponse(BaseModel):
    id: int
    user_id: int | None
    event_name: str
    properties: dict
    created_at: str


class EventCountResponse(BaseModel):
    event_name: str
    count: int


@router.post("/events", response_model=dict)
def log_event(payload: EventPayload) -> dict:
    """Log a single analytics event."""
    with closing(get_conn()) as conn:
        conn.execute(
            "INSERT INTO events(user_id, event_name, properties_json, created_at) VALUES (?, ?, ?, ?)",
            (payload.user_id, payload.event_name, json.dumps(payload.properties), utcnow_iso()),
        )
        conn.commit()
    return {"status": "logged"}


@router.post("/events/batch", response_model=dict)
def log_events_batch(payload: BatchEventPayload) -> dict:
    """Log a batch of analytics events."""
    now = utcnow_iso()
    with closing(get_conn()) as conn:
        for event in payload.events:
            conn.execute(
                "INSERT INTO events(user_id, event_name, properties_json, created_at) VALUES (?, ?, ?, ?)",
                (event.user_id, event.event_name, json.dumps(event.properties), now),
            )
        conn.commit()
    return {"status": "logged", "count": len(payload.events)}


@router.get("/events/{user_id}", response_model=list[EventResponse])
def get_user_events(
    user_id: int,
    event_name: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
) -> list[EventResponse]:
    """Get events for a specific user."""
    with closing(get_conn()) as conn:
        query = "SELECT * FROM events WHERE user_id=?"
        params: list = [user_id]
        if event_name:
            query += " AND event_name=?"
            params.append(event_name)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(query, params).fetchall()

    return [
        EventResponse(
            id=r["id"],
            user_id=r["user_id"],
            event_name=r["event_name"],
            properties=json.loads(r["properties_json"]),
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.get("/events-summary/{user_id}", response_model=list[EventCountResponse])
def get_events_summary(user_id: int) -> list[EventCountResponse]:
    """Get event counts per event type for a user."""
    with closing(get_conn()) as conn:
        rows = conn.execute(
            "SELECT event_name, COUNT(*) as count FROM events WHERE user_id=? GROUP BY event_name ORDER BY count DESC",
            (user_id,),
        ).fetchall()
    return [EventCountResponse(event_name=r["event_name"], count=r["count"]) for r in rows]
