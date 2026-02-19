from __future__ import annotations

import json
from contextlib import closing
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException

from app.constants import DISALLOWED_WORKOUT_TERMS, PHASES, TRACKS
from app.db import get_conn, parse_iso_utc, utcnow_iso
from app.domain.plan_engine import generate_weekly_plan
from app.domain.readiness import compute_readiness
from app.domain.taper import COGNITIVE_DRILLS, get_cognitive_drill, get_water_safety_warnings, is_pr_locked, is_taper_period
from app.models import (
    ChecklistResponse,
    ChecklistUpdate,
    DailyWorkoutResponse,
    MissionResponse,
    OnboardingPayload,
    OnboardingResponse,
    PlanResponse,
    ReadinessResponse,
    SessionPayload,
    StatusResponse,
    UserResponse,
    WeeklyPlanResponse,
    WorkoutBlockResponse,
)

router = APIRouter(prefix="/api/v1")


def find_phase(day: int) -> dict[str, Any]:
    for phase in PHASES:
        if phase["day_start"] <= day <= phase["day_end"]:
            return phase
    return PHASES[-1]


def _current_utc_day() -> datetime.date:
    return datetime.now(timezone.utc).date()


def _get_user_or_404(user_id: int):
    with closing(get_conn()) as conn:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/onboarding", response_model=OnboardingResponse)
def onboarding(payload: OnboardingPayload) -> OnboardingResponse:
    if payload.track_id not in TRACKS:
        raise HTTPException(status_code=400, detail="Unknown track")

    created_at = utcnow_iso()
    with closing(get_conn()) as conn:
        user_id = conn.execute(
            """
            INSERT INTO users(nickname, age, track_id, target_date, constraints_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.nickname,
                payload.age,
                payload.track_id,
                payload.target_date.isoformat(),
                json.dumps(payload.constraints),
                created_at,
            ),
        ).lastrowid
        conn.execute(
            "INSERT INTO baselines(user_id, baseline_json) VALUES (?, ?)",
            (user_id, payload.baseline.model_dump_json()),
        )
        conn.execute(
            "INSERT INTO checklist(user_id, sleep_done, hydration_done, mobility_done, nutrition_done, updated_at) VALUES (?, 0, 0, 0, 0, ?)",
            (user_id, created_at),
        )
        conn.commit()

    return OnboardingResponse(user_id=user_id, plan_days=90, message="Protocol initialized")


@router.get("/user/{user_id}", response_model=UserResponse)
def get_user(user_id: int) -> UserResponse:
    user = _get_user_or_404(user_id)
    return UserResponse(
        id=user["id"],
        nickname=user["nickname"],
        age=user["age"],
        track_id=user["track_id"],
        target_date=user["target_date"],
        constraints=json.loads(user["constraints_json"]),
        created_at=user["created_at"],
    )


@router.get("/checklist/{user_id}", response_model=ChecklistResponse)
def get_checklist(user_id: int) -> ChecklistResponse:
    _get_user_or_404(user_id)
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT * FROM checklist WHERE user_id=?", (user_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Checklist not found")
    return ChecklistResponse(
        user_id=row["user_id"],
        sleep_done=bool(row["sleep_done"]),
        hydration_done=bool(row["hydration_done"]),
        mobility_done=bool(row["mobility_done"]),
        nutrition_done=bool(row["nutrition_done"]),
        updated_at=row["updated_at"],
    )


@router.post("/checklist", response_model=StatusResponse)
def update_checklist(payload: ChecklistUpdate) -> StatusResponse:
    _get_user_or_404(payload.user_id)
    with closing(get_conn()) as conn:
        conn.execute(
            """
            UPDATE checklist SET sleep_done=?, hydration_done=?, mobility_done=?, nutrition_done=?, updated_at=?
            WHERE user_id=?
            """,
            (
                int(payload.sleep_done),
                int(payload.hydration_done),
                int(payload.mobility_done),
                int(payload.nutrition_done),
                utcnow_iso(),
                payload.user_id,
            ),
        )
        conn.commit()
    return StatusResponse(status="updated")


@router.post("/session", response_model=StatusResponse)
def log_session(payload: SessionPayload) -> StatusResponse:
    _get_user_or_404(payload.user_id)
    lower_workout = payload.workout_type.lower()
    if any(term in lower_workout for term in DISALLOWED_WORKOUT_TERMS):
        raise HTTPException(status_code=400, detail="Workout type violates water safety rules")

    with closing(get_conn()) as conn:
        conn.execute(
            """
            INSERT INTO sessions(user_id, workout_type, duration_minutes, rpe, pain_flag, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.user_id,
                payload.workout_type,
                payload.duration_minutes,
                payload.rpe,
                int(payload.pain_flag),
                payload.notes,
                utcnow_iso(),
            ),
        )
        conn.commit()
    return StatusResponse(status="logged")


@router.get("/mission/{user_id}", response_model=MissionResponse)
def mission(user_id: int) -> MissionResponse:
    user = _get_user_or_404(user_id)
    with closing(get_conn()) as conn:
        sessions = conn.execute("SELECT * FROM sessions WHERE user_id=? ORDER BY created_at DESC LIMIT 8", (user_id,)).fetchall()

    start = parse_iso_utc(user["created_at"]).date()
    day = min(90, max(1, (_current_utc_day() - start).days + 1))
    phase = find_phase(day)

    recent_pain = any(s["pain_flag"] for s in sessions if (datetime.now(timezone.utc) - parse_iso_utc(s["created_at"])).days <= 2)
    is_deload = recent_pain

    workout = {
        "Foundation": "Aerobic base run + mobility",
        "Power": "Intervals Run 4x800m",
        "Peak": "Selection simulation circuit",
        "Simulation + Taper": "Short simulation + guided recovery",
    }[phase["name"]]

    intensity = "LOW" if is_deload else ("HIGH" if phase["name"] in {"Power", "Peak"} else "MODERATE")
    note = "Pain flag in last 48h: deload enforced." if is_deload else None

    return MissionResponse(
        day=day,
        phase=phase["name"],
        operational_status="Ready for deployment" if day > 7 and not is_deload else "Recovery protocol active" if is_deload else "Building foundation",
        title="Recovery walk + mobility" if is_deload else workout,
        intensity=intensity,
        target_pace="4:45/km" if is_deload else ("3:15/km" if "Intervals" in workout else "4:30/km"),
        rest_seconds=120 if is_deload else 90,
        safety_note=note,
    )


@router.get("/readiness/{user_id}", response_model=ReadinessResponse)
def readiness(user_id: int) -> ReadinessResponse:
    with closing(get_conn()) as conn:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        baseline_row = conn.execute("SELECT baseline_json FROM baselines WHERE user_id=?", (user_id,)).fetchone()
        checklist = conn.execute("SELECT * FROM checklist WHERE user_id=?", (user_id,)).fetchone()
        sessions = conn.execute("SELECT * FROM sessions WHERE user_id=? ORDER BY created_at", (user_id,)).fetchall()
    if not user or not baseline_row:
        raise HTTPException(status_code=404, detail="User not found")

    baseline = json.loads(baseline_row["baseline_json"])
    result = compute_readiness(user, baseline, checklist, sessions)
    return ReadinessResponse(
        score=round(result.total * 100, 1),
        subscores={
            "running": round(result.running * 100, 1) if result.running is not None else None,
            "strength": round(result.strength * 100, 1) if result.strength is not None else None,
            "field": round(result.field * 100, 1) if result.field is not None else None,
            "water": round(result.water * 100, 1) if result.water is not None else None,
            "recovery": round(result.recovery * 100, 1) if result.recovery is not None else None,
        },
        rank_percentile=max(1, int(100 - result.total * 75)),
        delta_week=round(min(4.5, len(sessions) * 0.2), 1),
        fatigue_flag=result.fatigue_flag,
        recommended_intensity=result.recommended_intensity,
    )


@router.get("/plan/{user_id}", response_model=PlanResponse)
def plan(user_id: int) -> PlanResponse:
    user = _get_user_or_404(user_id)
    return PlanResponse(
        track=TRACKS[user["track_id"]]["name"],
        days=90,
        phases=PHASES,
        weekly_cadence="5 training days + 2 recovery days",
        safety=[
            "Load progression capped near 10% per week.",
            "At least one full rest day per week.",
            "Auto-deload triggers on pain or persistent high fatigue.",
            "No breath-hold or underwater challenge prescriptions.",
        ],
    )


@router.get("/cognitive-drill/{user_id}")
def cognitive_drill(user_id: int):
    """Get a cognitive drill for Hovlim users (cycles based on week)."""
    user = _get_user_or_404(user_id)
    start = parse_iso_utc(user["created_at"]).date()
    current_day = min(90, max(1, (_current_utc_day() - start).days + 1))
    week_number = ((current_day - 1) // 7) + 1
    drill = get_cognitive_drill((week_number - 1) % len(COGNITIVE_DRILLS))
    return {
        "track_id": user["track_id"],
        "is_hovlim": user["track_id"] == "hovlim",
        "drill": drill,
    }


@router.get("/taper-status/{user_id}")
def taper_status(user_id: int):
    """Get taper status for Yom Sayerot users."""
    user = _get_user_or_404(user_id)
    start = parse_iso_utc(user["created_at"]).date()
    current_day = min(90, max(1, (_current_utc_day() - start).days + 1))
    return {
        "track_id": user["track_id"],
        "current_day": current_day,
        "is_taper": is_taper_period(current_day),
        "pr_locked": is_pr_locked(current_day, user["track_id"]),
    }


@router.get("/water-safety/{workout_type}")
def water_safety(workout_type: str):
    """Get water safety warnings for a given workout type."""
    warnings = get_water_safety_warnings(workout_type)
    return {"workout_type": workout_type, "warnings": warnings}


@router.get("/plan/{user_id}/week", response_model=WeeklyPlanResponse)
def weekly_plan(user_id: int) -> WeeklyPlanResponse:
    _get_user_or_404(user_id)
    wp = generate_weekly_plan(user_id)
    return WeeklyPlanResponse(
        user_id=wp.user_id,
        week_number=wp.week_number,
        phase_name=wp.phase_name,
        days=[
            DailyWorkoutResponse(
                day_number=d.day_number,
                day_of_week=d.day_of_week,
                workout_type=d.workout_type,
                title=d.title,
                intensity=d.intensity,
                blocks=[
                    WorkoutBlockResponse(
                        name=b.name,
                        category=b.category,
                        duration_minutes=b.duration_minutes,
                        description=b.description,
                    )
                    for b in d.blocks
                ],
                is_rest_day=d.is_rest_day,
                safety_notes=d.safety_notes,
            )
            for d in wp.days
        ],
        adjustments=wp.adjustments,
    )


@router.delete("/user/{user_id}", response_model=StatusResponse)
def delete_user(user_id: int) -> StatusResponse:
    _get_user_or_404(user_id)
    with closing(get_conn()) as conn:
        conn.execute("DELETE FROM users WHERE id=?", (user_id,))
        conn.commit()
    return StatusResponse(status="deleted")
