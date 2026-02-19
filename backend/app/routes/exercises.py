"""Exercise library and workout template endpoints."""
from __future__ import annotations

import json
from contextlib import closing

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.db import get_conn

router = APIRouter(prefix="/api/v1", tags=["exercises"])


class ExerciseResponse(BaseModel):
    id: int
    name: str
    category: str
    muscle_groups: str
    cues: str
    common_mistakes: str
    safety_notes: str
    media_url: str


class WorkoutTemplateResponse(BaseModel):
    id: int
    track_id: str
    phase: str
    day_type: str
    title: str
    blocks: list[dict]


@router.get("/exercises", response_model=list[ExerciseResponse])
def list_exercises(
    category: str | None = Query(default=None, description="Filter by category"),
) -> list[ExerciseResponse]:
    with closing(get_conn()) as conn:
        if category:
            rows = conn.execute("SELECT * FROM exercises WHERE category=? ORDER BY name", (category,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM exercises ORDER BY name").fetchall()
    return [
        ExerciseResponse(
            id=r["id"],
            name=r["name"],
            category=r["category"],
            muscle_groups=r["muscle_groups"],
            cues=r["cues"],
            common_mistakes=r["common_mistakes"],
            safety_notes=r["safety_notes"],
            media_url=r["media_url"],
        )
        for r in rows
    ]


@router.get("/exercises/{exercise_id}", response_model=ExerciseResponse)
def get_exercise(exercise_id: int) -> ExerciseResponse:
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT * FROM exercises WHERE id=?", (exercise_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Exercise not found")
    return ExerciseResponse(
        id=row["id"],
        name=row["name"],
        category=row["category"],
        muscle_groups=row["muscle_groups"],
        cues=row["cues"],
        common_mistakes=row["common_mistakes"],
        safety_notes=row["safety_notes"],
        media_url=row["media_url"],
    )


@router.get("/workout-templates", response_model=list[WorkoutTemplateResponse])
def list_workout_templates(
    track_id: str | None = Query(default=None),
    phase: str | None = Query(default=None),
) -> list[WorkoutTemplateResponse]:
    with closing(get_conn()) as conn:
        query = "SELECT * FROM workout_templates WHERE 1=1"
        params: list = []
        if track_id:
            query += " AND track_id=?"
            params.append(track_id)
        if phase:
            query += " AND phase=?"
            params.append(phase)
        query += " ORDER BY track_id, phase, id"
        rows = conn.execute(query, params).fetchall()
    return [
        WorkoutTemplateResponse(
            id=r["id"],
            track_id=r["track_id"],
            phase=r["phase"],
            day_type=r["day_type"],
            title=r["title"],
            blocks=json.loads(r["blocks_json"]),
        )
        for r in rows
    ]


@router.get("/workout-templates/{template_id}", response_model=WorkoutTemplateResponse)
def get_workout_template(template_id: int) -> WorkoutTemplateResponse:
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT * FROM workout_templates WHERE id=?", (template_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Workout template not found")
    return WorkoutTemplateResponse(
        id=row["id"],
        track_id=row["track_id"],
        phase=row["phase"],
        day_type=row["day_type"],
        title=row["title"],
        blocks=json.loads(row["blocks_json"]),
    )
