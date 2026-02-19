from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

ConstraintType = Literal[
    "none",
    "knee_pain",
    "ankle_pain",
    "lower_back_pain",
    "shoulder_pain",
    "pool_unavailable",
    "limited_equipment",
]


class BaselineMetrics(BaseModel):
    run_3k_seconds: int = Field(..., gt=500, lt=1800)
    pushups_max: int = Field(..., ge=0, le=250)
    pullups_max: int = Field(..., ge=0, le=80)
    crawl_30m_seconds: int | None = Field(default=None, ge=15, le=120)
    swim_400m_seconds: int | None = Field(default=None, ge=240, le=1800)
    tread_water_seconds: int | None = Field(default=None, ge=30, le=3600)


class OnboardingPayload(BaseModel):
    nickname: str = Field(..., min_length=2, max_length=48)
    age: int = Field(..., ge=16, le=30)
    track_id: str
    target_date: date
    constraints: list[ConstraintType] = Field(default_factory=list)
    baseline: BaselineMetrics


class OnboardingResponse(BaseModel):
    user_id: int
    plan_days: int
    message: str


class ChecklistUpdate(BaseModel):
    user_id: int
    sleep_done: bool
    hydration_done: bool
    mobility_done: bool
    nutrition_done: bool


class ChecklistResponse(BaseModel):
    user_id: int
    sleep_done: bool
    hydration_done: bool
    mobility_done: bool
    nutrition_done: bool
    updated_at: str


class SessionPayload(BaseModel):
    user_id: int
    workout_type: str = Field(..., min_length=3, max_length=160)
    duration_minutes: int = Field(..., ge=5, le=240)
    rpe: int = Field(..., ge=1, le=10)
    pain_flag: bool = False
    notes: str = Field(default="", max_length=500)


class UserResponse(BaseModel):
    id: int
    nickname: str
    age: int
    track_id: str
    target_date: str
    constraints: list[str]
    created_at: str


class MissionResponse(BaseModel):
    day: int
    phase: str
    operational_status: str
    title: str
    intensity: str
    target_pace: str
    rest_seconds: int
    safety_note: str | None = None


class ReadinessResponse(BaseModel):
    score: float
    subscores: dict[str, float | None]
    rank_percentile: int
    delta_week: float
    fatigue_flag: bool
    recommended_intensity: str


class PlanResponse(BaseModel):
    track: str
    days: int
    phases: list[dict[str, int | str]]
    weekly_cadence: str
    safety: list[str]


class WorkoutBlockResponse(BaseModel):
    name: str
    category: str
    duration_minutes: int
    description: str


class DailyWorkoutResponse(BaseModel):
    day_number: int
    day_of_week: str
    workout_type: str
    title: str
    intensity: str
    blocks: list[WorkoutBlockResponse]
    is_rest_day: bool
    safety_notes: list[str]


class WeeklyPlanResponse(BaseModel):
    user_id: int
    week_number: int
    phase_name: str
    days: list[DailyWorkoutResponse]
    adjustments: list[str]


class StatusResponse(BaseModel):
    status: str
