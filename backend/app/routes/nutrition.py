"""Lightweight nutrition logging endpoints."""
from __future__ import annotations

from contextlib import closing
from datetime import date

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.db import get_conn, utcnow_iso

router = APIRouter(prefix="/api/v1/nutrition", tags=["nutrition"])


class NutritionLogPayload(BaseModel):
    user_id: int
    log_date: date
    protein_grams: int = Field(0, ge=0, le=500)
    hydration_ml: int = Field(0, ge=0, le=10000)
    calories: int = Field(0, ge=0, le=10000)
    notes: str = Field("", max_length=500)


class NutritionLogResponse(BaseModel):
    id: int
    user_id: int
    log_date: str
    protein_grams: int
    hydration_ml: int
    calories: int
    notes: str


class NutritionSummaryResponse(BaseModel):
    user_id: int
    avg_protein: float
    avg_hydration: float
    avg_calories: float
    days_logged: int


@router.post("/log", response_model=NutritionLogResponse)
def log_nutrition(payload: NutritionLogPayload) -> NutritionLogResponse:
    """Log daily nutrition data."""
    with closing(get_conn()) as conn:
        if not conn.execute("SELECT 1 FROM users WHERE id=?", (payload.user_id,)).fetchone():
            raise HTTPException(status_code=404, detail="User not found")

        existing = conn.execute(
            "SELECT id FROM nutrition_logs WHERE user_id=? AND log_date=?",
            (payload.user_id, payload.log_date.isoformat()),
        ).fetchone()

        if existing:
            conn.execute(
                """UPDATE nutrition_logs SET protein_grams=?, hydration_ml=?, calories=?, notes=?
                WHERE id=?""",
                (payload.protein_grams, payload.hydration_ml, payload.calories, payload.notes, existing["id"]),
            )
            row_id = existing["id"]
        else:
            row_id = conn.execute(
                """INSERT INTO nutrition_logs(user_id, log_date, protein_grams, hydration_ml, calories, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (payload.user_id, payload.log_date.isoformat(), payload.protein_grams,
                 payload.hydration_ml, payload.calories, payload.notes, utcnow_iso()),
            ).lastrowid
        conn.commit()

    return NutritionLogResponse(
        id=row_id,
        user_id=payload.user_id,
        log_date=payload.log_date.isoformat(),
        protein_grams=payload.protein_grams,
        hydration_ml=payload.hydration_ml,
        calories=payload.calories,
        notes=payload.notes,
    )


@router.get("/history/{user_id}", response_model=list[NutritionLogResponse])
def get_nutrition_history(
    user_id: int,
    limit: int = Query(default=30, ge=1, le=365),
) -> list[NutritionLogResponse]:
    """Get nutrition log history for a user."""
    with closing(get_conn()) as conn:
        rows = conn.execute(
            "SELECT * FROM nutrition_logs WHERE user_id=? ORDER BY log_date DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()

    return [
        NutritionLogResponse(
            id=r["id"],
            user_id=r["user_id"],
            log_date=r["log_date"],
            protein_grams=r["protein_grams"],
            hydration_ml=r["hydration_ml"],
            calories=r["calories"],
            notes=r["notes"],
        )
        for r in rows
    ]


@router.get("/summary/{user_id}", response_model=NutritionSummaryResponse)
def get_nutrition_summary(user_id: int) -> NutritionSummaryResponse:
    """Get a 7-day nutrition summary for a user."""
    with closing(get_conn()) as conn:
        row = conn.execute(
            """SELECT
                AVG(protein_grams) as avg_protein,
                AVG(hydration_ml) as avg_hydration,
                AVG(calories) as avg_calories,
                COUNT(*) as days_logged
            FROM nutrition_logs WHERE user_id=?
            ORDER BY log_date DESC LIMIT 7""",
            (user_id,),
        ).fetchone()

    return NutritionSummaryResponse(
        user_id=user_id,
        avg_protein=round(row["avg_protein"] or 0, 1),
        avg_hydration=round(row["avg_hydration"] or 0, 1),
        avg_calories=round(row["avg_calories"] or 0, 1),
        days_logged=row["days_logged"] or 0,
    )
