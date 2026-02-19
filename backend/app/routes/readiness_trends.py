"""Enhanced readiness dashboard: snapshots, trends, and milestones."""
from __future__ import annotations

import json
from contextlib import closing
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db import get_conn, utcnow_iso
from app.domain.benchmarks import BENCHMARK_TIERS, classify_tier
from app.domain.readiness import compute_readiness

router = APIRouter(prefix="/api/v1", tags=["readiness-trends"])


class SnapshotResponse(BaseModel):
    date: str
    total_score: float
    subscores: dict[str, float | None]
    fatigue_flag: bool
    recommended_intensity: str


class TrendResponse(BaseModel):
    user_id: int
    current: SnapshotResponse
    history: list[SnapshotResponse]
    weekly_delta: float
    milestones: list[dict]


def _take_snapshot(user_id: int) -> SnapshotResponse | None:
    """Compute and store a readiness snapshot for today."""
    with closing(get_conn()) as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if not user:
            return None
        baseline_row = conn.execute("SELECT baseline_json FROM baselines WHERE user_id=?", (user_id,)).fetchone()
        if not baseline_row:
            return None
        checklist = conn.execute("SELECT * FROM checklist WHERE user_id=?", (user_id,)).fetchone()
        sessions = conn.execute("SELECT * FROM sessions WHERE user_id=? ORDER BY created_at", (user_id,)).fetchall()

    baseline = json.loads(baseline_row["baseline_json"])
    result = compute_readiness(user, baseline, checklist, sessions)
    today = datetime.now(timezone.utc).date().isoformat()

    subscores = {
        "running": round(result.running * 100, 1) if result.running is not None else None,
        "strength": round(result.strength * 100, 1) if result.strength is not None else None,
        "field": round(result.field * 100, 1) if result.field is not None else None,
        "water": round(result.water * 100, 1) if result.water is not None else None,
        "recovery": round(result.recovery * 100, 1) if result.recovery is not None else None,
    }
    total = round(result.total * 100, 1)

    with closing(get_conn()) as conn:
        existing = conn.execute(
            "SELECT id FROM readiness_snapshots WHERE user_id=? AND snapshot_date=?",
            (user_id, today),
        ).fetchone()
        if existing:
            conn.execute(
                """UPDATE readiness_snapshots SET total_score=?, subscores_json=?,
                   fatigue_flag=?, recommended_intensity=? WHERE id=?""",
                (total, json.dumps(subscores), int(result.fatigue_flag), result.recommended_intensity, existing["id"]),
            )
        else:
            conn.execute(
                """INSERT INTO readiness_snapshots(user_id, snapshot_date, total_score, subscores_json,
                   fatigue_flag, recommended_intensity, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user_id, today, total, json.dumps(subscores),
                 int(result.fatigue_flag), result.recommended_intensity, utcnow_iso()),
            )
        conn.commit()

    return SnapshotResponse(
        date=today,
        total_score=total,
        subscores=subscores,
        fatigue_flag=result.fatigue_flag,
        recommended_intensity=result.recommended_intensity,
    )


def _compute_milestones(user_id: int) -> list[dict]:
    """Compute next milestone for each benchmark metric."""
    with closing(get_conn()) as conn:
        baseline_row = conn.execute("SELECT baseline_json FROM baselines WHERE user_id=?", (user_id,)).fetchone()
        latest_bench = conn.execute(
            "SELECT metrics_json FROM benchmark_tests WHERE user_id=? ORDER BY test_date DESC LIMIT 1",
            (user_id,),
        ).fetchone()

    if not baseline_row:
        return []

    current = json.loads(latest_bench["metrics_json"]) if latest_bench else json.loads(baseline_row["baseline_json"])
    milestones = []
    for key, tier_info in BENCHMARK_TIERS.items():
        val = current.get(key)
        if val is None:
            continue
        tier = classify_tier(key, val)
        if tier == "elite":
            milestones.append({
                "metric": key,
                "label": tier_info["label"],
                "current_tier": tier,
                "message": "Elite level achieved!",
            })
        else:
            next_target = {"sub-starter": "starter", "starter": "solid", "solid": "elite"}.get(tier, "solid")
            target_val = tier_info.get(next_target)
            if target_val is not None:
                if tier_info["direction"] == "lower_is_better":
                    gap = val - target_val
                    milestones.append({
                        "metric": key,
                        "label": tier_info["label"],
                        "current_tier": tier,
                        "next_tier": next_target,
                        "target_value": target_val,
                        "gap": round(gap, 1),
                        "message": f"Need {round(gap, 1)}s faster to reach {next_target}",
                    })
                else:
                    gap = target_val - val
                    milestones.append({
                        "metric": key,
                        "label": tier_info["label"],
                        "current_tier": tier,
                        "next_tier": next_target,
                        "target_value": target_val,
                        "gap": round(gap, 1),
                        "message": f"Need {round(gap, 1)} more to reach {next_target}",
                    })
    return milestones


@router.get("/readiness/{user_id}/trends", response_model=TrendResponse)
def readiness_trends(user_id: int) -> TrendResponse:
    """Get readiness trends with history, weekly delta, and milestones."""
    current = _take_snapshot(user_id)
    if not current:
        raise HTTPException(status_code=404, detail="User not found")

    with closing(get_conn()) as conn:
        rows = conn.execute(
            "SELECT * FROM readiness_snapshots WHERE user_id=? ORDER BY snapshot_date DESC LIMIT 30",
            (user_id,),
        ).fetchall()

    history = [
        SnapshotResponse(
            date=r["snapshot_date"],
            total_score=r["total_score"],
            subscores=json.loads(r["subscores_json"]),
            fatigue_flag=bool(r["fatigue_flag"]),
            recommended_intensity=r["recommended_intensity"],
        )
        for r in rows
    ]

    weekly_delta = 0.0
    if len(history) >= 2:
        week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).date().isoformat()
        past_scores = [h for h in history if h.date <= week_ago]
        if past_scores:
            weekly_delta = round(current.total_score - past_scores[0].total_score, 1)

    milestones = _compute_milestones(user_id)

    return TrendResponse(
        user_id=user_id,
        current=current,
        history=history,
        weekly_delta=weekly_delta,
        milestones=milestones,
    )
