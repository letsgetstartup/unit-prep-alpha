"""Streak, XP, and motivation endpoints."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.domain.streaks import add_xp, get_streak_info, get_weekly_compliance, update_streak

router = APIRouter(prefix="/api/v1", tags=["streaks"])


class StreakResponse(BaseModel):
    current_streak: int
    longest_streak: int
    total_xp: int
    last_activity_date: str | None


class ComplianceResponse(BaseModel):
    sessions_this_week: int
    target_sessions: int
    session_compliance: float
    checklist_score: float
    overall_compliance: float


class UpdateStreakResponse(BaseModel):
    current_streak: int
    longest_streak: int
    total_xp: int
    xp_earned: int


@router.get("/streaks/{user_id}", response_model=StreakResponse)
def get_streaks(user_id: int) -> StreakResponse:
    info = get_streak_info(user_id)
    return StreakResponse(**info)


@router.post("/streaks/{user_id}/activity", response_model=UpdateStreakResponse)
def record_activity(user_id: int) -> UpdateStreakResponse:
    """Record a daily activity to update streak and earn XP."""
    result = update_streak(user_id)
    return UpdateStreakResponse(**result)


@router.get("/compliance/{user_id}", response_model=ComplianceResponse)
def weekly_compliance(user_id: int) -> ComplianceResponse:
    return ComplianceResponse(**get_weekly_compliance(user_id))
