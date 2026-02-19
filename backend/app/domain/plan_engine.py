"""Adaptive plan engine that generates weekly training schedules.

Uses track-specific templates, user constraints, current phase/day,
recent session data, and fatigue/pain signals to produce a personalized
7-day training plan.
"""
from __future__ import annotations

import json
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

from app.constants import PHASES, TRACKS
from app.db import get_conn, parse_iso_utc
from app.domain.taper import compute_taper_factor, get_cognitive_drill, get_taper_adjustments, get_water_safety_warnings, is_taper_period


@dataclass
class WorkoutBlock:
    name: str
    category: str  # warmup, main, cooldown
    duration_minutes: int
    description: str
    exercises: list[str] = field(default_factory=list)
    sets: int = 1
    rest_seconds: int = 60


@dataclass
class DailyWorkout:
    day_number: int
    day_of_week: str
    workout_type: str
    title: str
    intensity: str
    blocks: list[WorkoutBlock]
    is_rest_day: bool = False
    safety_notes: list[str] = field(default_factory=list)


@dataclass
class WeeklyPlan:
    user_id: int
    week_number: int
    phase_name: str
    days: list[DailyWorkout]
    adjustments: list[str] = field(default_factory=list)


WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

TRACK_WEEKLY_TEMPLATES: dict[str, dict[str, list[dict[str, Any]]]] = {
    "matkal": {
        "Foundation": [
            {"type": "intervals", "title": "Easy Intervals + Mobility", "intensity": "MODERATE"},
            {"type": "strength", "title": "Strength Endurance Circuit", "intensity": "MODERATE"},
            {"type": "aerobic", "title": "Easy Aerobic Run + Crawl Technique", "intensity": "LOW"},
            {"type": "hill", "title": "Hill Repeats + Core", "intensity": "MODERATE"},
            {"type": "circuit", "title": "Field Conditioning Circuit", "intensity": "MODERATE"},
            {"type": "rest", "title": "Rest / Active Recovery", "intensity": "LOW"},
            {"type": "long_run", "title": "Progressive Long Run", "intensity": "LOW"},
        ],
        "Power": [
            {"type": "intervals", "title": "Intervals Run 4x800m", "intensity": "HIGH"},
            {"type": "strength", "title": "Strength Endurance + Carries", "intensity": "HIGH"},
            {"type": "aerobic", "title": "Easy Aerobic Run + Technique", "intensity": "LOW"},
            {"type": "hill", "title": "Hill Repeats / Tempo Run + Core", "intensity": "HIGH"},
            {"type": "circuit", "title": "Selection Simulation Circuit", "intensity": "HIGH"},
            {"type": "rest", "title": "Rest / Active Recovery", "intensity": "LOW"},
            {"type": "long_run", "title": "Long Run or Ruck Walk", "intensity": "MODERATE"},
        ],
        "Peak": [
            {"type": "intervals", "title": "Speed Intervals 6x400m", "intensity": "HIGH"},
            {"type": "strength", "title": "Max Strength Endurance Test", "intensity": "HIGH"},
            {"type": "aerobic", "title": "Recovery Run + Mobility", "intensity": "LOW"},
            {"type": "circuit", "title": "Mixed Energy Circuit", "intensity": "HIGH"},
            {"type": "circuit", "title": "Full Simulation Circuit", "intensity": "HIGH"},
            {"type": "rest", "title": "Rest / Active Recovery", "intensity": "LOW"},
            {"type": "long_run", "title": "Moderate Long Run", "intensity": "MODERATE"},
        ],
        "Simulation + Taper": [
            {"type": "intervals", "title": "Short Sharp Intervals", "intensity": "MODERATE"},
            {"type": "strength", "title": "Light Strength Maintenance", "intensity": "LOW"},
            {"type": "rest", "title": "Rest / Guided Recovery", "intensity": "LOW"},
            {"type": "circuit", "title": "Short Simulation + Recovery", "intensity": "MODERATE"},
            {"type": "aerobic", "title": "Easy Shakeout Run", "intensity": "LOW"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "rest", "title": "Pre-Selection Rest", "intensity": "LOW"},
        ],
    },
    "shayetet13": {
        "Foundation": [
            {"type": "swim", "title": "Pool: Technique + Aerobic Swim", "intensity": "MODERATE"},
            {"type": "intervals", "title": "Intervals Run + Upper Body", "intensity": "MODERATE"},
            {"type": "swim", "title": "Pool: Mixed Intervals + Treading", "intensity": "MODERATE"},
            {"type": "aerobic", "title": "Sand/Soft-Surface Tempo + Legs", "intensity": "MODERATE"},
            {"type": "strength", "title": "Full-Body Circuit (Carry + Pull/Push)", "intensity": "MODERATE"},
            {"type": "rest", "title": "Rest / Mobility", "intensity": "LOW"},
            {"type": "long_run", "title": "Long Aerobic (Run or Swim)", "intensity": "LOW"},
        ],
        "Power": [
            {"type": "swim", "title": "Pool: Power Swim Intervals", "intensity": "HIGH"},
            {"type": "intervals", "title": "Beach Intervals + Carries", "intensity": "HIGH"},
            {"type": "swim", "title": "Pool: Distance Swim + Water Tread", "intensity": "HIGH"},
            {"type": "hill", "title": "Sand Hills + Core", "intensity": "HIGH"},
            {"type": "strength", "title": "Full-Body Strength Circuit", "intensity": "HIGH"},
            {"type": "rest", "title": "Rest / Mobility", "intensity": "LOW"},
            {"type": "long_run", "title": "Long Run or Open Water Swim", "intensity": "MODERATE"},
        ],
        "Peak": [
            {"type": "swim", "title": "Pool: Race-Pace Swim Sets", "intensity": "HIGH"},
            {"type": "intervals", "title": "Speed Intervals + Pull-ups", "intensity": "HIGH"},
            {"type": "swim", "title": "Pool: Extended Tread + Drills", "intensity": "HIGH"},
            {"type": "circuit", "title": "Beach Simulation Circuit", "intensity": "HIGH"},
            {"type": "strength", "title": "Max Endurance Test", "intensity": "HIGH"},
            {"type": "rest", "title": "Rest / Active Recovery", "intensity": "LOW"},
            {"type": "aerobic", "title": "Easy Swim or Run", "intensity": "LOW"},
        ],
        "Simulation + Taper": [
            {"type": "swim", "title": "Light Swim Technique", "intensity": "LOW"},
            {"type": "intervals", "title": "Short Intervals Maintenance", "intensity": "MODERATE"},
            {"type": "rest", "title": "Rest / Guided Recovery", "intensity": "LOW"},
            {"type": "circuit", "title": "Short Simulation", "intensity": "MODERATE"},
            {"type": "aerobic", "title": "Easy Shakeout", "intensity": "LOW"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "rest", "title": "Pre-Selection Rest", "intensity": "LOW"},
        ],
    },
    "hovlim": {
        "Foundation": [
            {"type": "aerobic", "title": "Tempo Run + Core/Posture", "intensity": "MODERATE"},
            {"type": "strength", "title": "Strength Endurance (Full Body) + Carry", "intensity": "MODERATE"},
            {"type": "swim", "title": "Pool: Aerobic Swim + Treading", "intensity": "MODERATE"},
            {"type": "intervals", "title": "Intervals / Hill Repeats + Mobility", "intensity": "MODERATE"},
            {"type": "circuit", "title": "Team-Style Circuit + Cognitive Drill", "intensity": "MODERATE"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "long_run", "title": "Long Aerobic + Recovery Protocol", "intensity": "LOW"},
        ],
        "Power": [
            {"type": "aerobic", "title": "Fast Tempo Run + Core", "intensity": "HIGH"},
            {"type": "strength", "title": "Heavy Strength Circuit + Carries", "intensity": "HIGH"},
            {"type": "swim", "title": "Pool: Power Swim Sets", "intensity": "HIGH"},
            {"type": "intervals", "title": "Hill Intervals + Mobility", "intensity": "HIGH"},
            {"type": "circuit", "title": "Leadership Circuit + Cognitive Drill", "intensity": "HIGH"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "long_run", "title": "Long Run + Decision Tasks", "intensity": "MODERATE"},
        ],
        "Peak": [
            {"type": "intervals", "title": "Speed Intervals + Core", "intensity": "HIGH"},
            {"type": "strength", "title": "Max Endurance Circuit", "intensity": "HIGH"},
            {"type": "swim", "title": "Pool: Race-Pace Swim", "intensity": "HIGH"},
            {"type": "circuit", "title": "Full Simulation + Cognitive", "intensity": "HIGH"},
            {"type": "aerobic", "title": "Recovery Run + Mobility", "intensity": "LOW"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "long_run", "title": "Moderate Long Run", "intensity": "MODERATE"},
        ],
        "Simulation + Taper": [
            {"type": "aerobic", "title": "Easy Tempo Run", "intensity": "LOW"},
            {"type": "strength", "title": "Light Maintenance", "intensity": "LOW"},
            {"type": "rest", "title": "Rest / Guided Recovery", "intensity": "LOW"},
            {"type": "circuit", "title": "Short Simulation + Cognitive", "intensity": "MODERATE"},
            {"type": "aerobic", "title": "Easy Shakeout Run", "intensity": "LOW"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "rest", "title": "Pre-Selection Rest", "intensity": "LOW"},
        ],
    },
    "yom_sayerot": {
        "Foundation": [
            {"type": "intervals", "title": "Intervals 10x200m", "intensity": "MODERATE"},
            {"type": "strength", "title": "Push/Pull Endurance + Core", "intensity": "MODERATE"},
            {"type": "aerobic", "title": "Easy Run + Crawl Technique", "intensity": "LOW"},
            {"type": "intervals", "title": "Shuttles (10-20-30m Repeats) + Legs", "intensity": "MODERATE"},
            {"type": "circuit", "title": "Simulation Circuit (Short) + Mobility", "intensity": "MODERATE"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "long_run", "title": "Moderate Long Run", "intensity": "LOW"},
        ],
        "Power": [
            {"type": "intervals", "title": "Intervals 6x400m", "intensity": "HIGH"},
            {"type": "strength", "title": "Max Push/Pull Circuit", "intensity": "HIGH"},
            {"type": "aerobic", "title": "Easy Run + Crawl Drills", "intensity": "LOW"},
            {"type": "intervals", "title": "Shuttle Sprints + Carries", "intensity": "HIGH"},
            {"type": "circuit", "title": "Full Simulation Circuit", "intensity": "HIGH"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "long_run", "title": "Long Run (Reduced Volume)", "intensity": "MODERATE"},
        ],
        "Peak": [
            {"type": "intervals", "title": "Speed Intervals 8x200m", "intensity": "HIGH"},
            {"type": "strength", "title": "Strength Endurance Test", "intensity": "HIGH"},
            {"type": "aerobic", "title": "Recovery Run + Mobility", "intensity": "LOW"},
            {"type": "circuit", "title": "Full Simulation + Crawl", "intensity": "HIGH"},
            {"type": "intervals", "title": "Short Sharp Shuttle Repeats", "intensity": "HIGH"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "long_run", "title": "Moderate Run", "intensity": "MODERATE"},
        ],
        "Simulation + Taper": [
            {"type": "intervals", "title": "Light Speed Work", "intensity": "LOW"},
            {"type": "strength", "title": "Light Maintenance", "intensity": "LOW"},
            {"type": "rest", "title": "Rest / Guided Recovery", "intensity": "LOW"},
            {"type": "aerobic", "title": "Easy Shakeout + Mobility", "intensity": "LOW"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "rest", "title": "Rest", "intensity": "LOW"},
            {"type": "rest", "title": "Pre-Event Rest", "intensity": "LOW"},
        ],
    },
}

WORKOUT_BLOCKS: dict[str, list[dict[str, Any]]] = {
    "intervals": [
        {"name": "Dynamic Warm-up", "category": "warmup", "duration_minutes": 8, "description": "Light jog + dynamic stretches + drills"},
        {"name": "Interval Set", "category": "main", "duration_minutes": 25, "description": "Run intervals at target pace with measured rest"},
        {"name": "Cooldown + Stretch", "category": "cooldown", "duration_minutes": 7, "description": "Easy jog + static stretching"},
    ],
    "strength": [
        {"name": "Warm-up", "category": "warmup", "duration_minutes": 8, "description": "Bodyweight circuit: jumping jacks, arm circles, squats"},
        {"name": "Strength Circuit", "category": "main", "duration_minutes": 30, "description": "Push-ups, pull-ups, dips, carries, core work"},
        {"name": "Cooldown", "category": "cooldown", "duration_minutes": 7, "description": "Foam rolling + stretching"},
    ],
    "aerobic": [
        {"name": "Warm-up", "category": "warmup", "duration_minutes": 5, "description": "Easy walk/jog progression"},
        {"name": "Aerobic Run", "category": "main", "duration_minutes": 30, "description": "Steady-state run at conversational pace"},
        {"name": "Cooldown + Mobility", "category": "cooldown", "duration_minutes": 10, "description": "Easy jog + mobility drills"},
    ],
    "hill": [
        {"name": "Warm-up", "category": "warmup", "duration_minutes": 8, "description": "Easy jog + strides"},
        {"name": "Hill Repeats", "category": "main", "duration_minutes": 25, "description": "Hard uphill efforts with jog-back recovery"},
        {"name": "Cooldown", "category": "cooldown", "duration_minutes": 7, "description": "Easy jog + stretching"},
    ],
    "circuit": [
        {"name": "Dynamic Warm-up", "category": "warmup", "duration_minutes": 8, "description": "Multi-movement warm-up with crawl prep"},
        {"name": "Circuit Training", "category": "main", "duration_minutes": 30, "description": "Rotating stations: shuttles, crawl, carry, push/pull"},
        {"name": "Cooldown", "category": "cooldown", "duration_minutes": 7, "description": "Walk + stretching + breathing"},
    ],
    "long_run": [
        {"name": "Warm-up", "category": "warmup", "duration_minutes": 5, "description": "Easy walk-to-jog"},
        {"name": "Long Run", "category": "main", "duration_minutes": 45, "description": "Progressive pace long run, maintaining aerobic zone"},
        {"name": "Cooldown + Mobility", "category": "cooldown", "duration_minutes": 10, "description": "Walk + full-body stretching"},
    ],
    "swim": [
        {"name": "Dry-land Warm-up", "category": "warmup", "duration_minutes": 5, "description": "Shoulder circles, arm swings, bodyweight squats"},
        {"name": "Swim Set", "category": "main", "duration_minutes": 35, "description": "Freestyle laps and treading water drills (supervised)"},
        {"name": "Cooldown", "category": "cooldown", "duration_minutes": 5, "description": "Easy backstroke + poolside stretching"},
    ],
    "rest": [
        {"name": "Active Recovery", "category": "main", "duration_minutes": 20, "description": "Light walk, foam rolling, guided stretching, or complete rest"},
    ],
}


def _find_phase(day: int) -> dict[str, Any]:
    for phase in PHASES:
        if phase["day_start"] <= day <= phase["day_end"]:
            return phase
    return PHASES[-1]


def _get_recent_sessions(user_id: int, days: int = 14) -> list[dict[str, Any]]:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    with closing(get_conn()) as conn:
        rows = conn.execute(
            "SELECT * FROM sessions WHERE user_id=? AND created_at>=? ORDER BY created_at DESC",
            (user_id, cutoff),
        ).fetchall()
    return [dict(r) for r in rows]


def _get_user_constraints(user_id: int) -> list[str]:
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT constraints_json FROM users WHERE id=?", (user_id,)).fetchone()
    if not row:
        return []
    return json.loads(row["constraints_json"])


def _apply_constraint_modifications(workout: dict[str, Any], constraints: list[str]) -> dict[str, Any]:
    """Modify a workout template based on user constraints."""
    modified = dict(workout)

    if "pool_unavailable" in constraints and modified["type"] == "swim":
        modified["type"] = "aerobic"
        modified["title"] = "Replacement: Aerobic Run + Mobility"
        modified["intensity"] = "MODERATE"

    if any(c in constraints for c in ("knee_pain", "ankle_pain")) and modified["type"] in ("hill", "intervals"):
        if modified["intensity"] == "HIGH":
            modified["intensity"] = "MODERATE"
            modified["title"] = f"{modified['title']} (reduced load)"

    if "shoulder_pain" in constraints and modified["type"] == "strength":
        modified["title"] = f"{modified['title']} (shoulder-modified)"

    if "lower_back_pain" in constraints and modified["type"] in ("strength", "circuit"):
        modified["title"] = f"{modified['title']} (core-modified)"

    return modified


def _apply_deload(workout: dict[str, Any], pain_count: int, fatigue_high: bool) -> dict[str, Any]:
    """Reduce intensity if pain or fatigue signals are present."""
    modified = dict(workout)
    if modified["type"] == "rest":
        return modified

    if pain_count > 0:
        modified["intensity"] = "LOW"
        modified["title"] = f"Deload: {modified['title']}"

    elif fatigue_high and modified["intensity"] == "HIGH":
        modified["intensity"] = "MODERATE"

    return modified


def generate_weekly_plan(user_id: int) -> WeeklyPlan:
    """Generate an adaptive weekly training plan for the user."""
    with closing(get_conn()) as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    if not user:
        raise ValueError(f"User {user_id} not found")

    track_id = user["track_id"]
    start_date = parse_iso_utc(user["created_at"]).date()
    today = datetime.now(timezone.utc).date()
    current_day = min(90, max(1, (today - start_date).days + 1))
    phase = _find_phase(current_day)
    phase_name = phase["name"]

    week_number = ((current_day - 1) // 7) + 1

    constraints = _get_user_constraints(user_id)
    sessions = _get_recent_sessions(user_id, days=14)

    pain_count = sum(1 for s in sessions if s.get("pain_flag"))
    high_load_count = sum(1 for s in sessions if (s.get("duration_minutes", 0) * s.get("rpe", 0)) >= 300)
    fatigue_high = high_load_count >= 5

    template = TRACK_WEEKLY_TEMPLATES.get(track_id, TRACK_WEEKLY_TEMPLATES["matkal"])
    phase_template = template.get(phase_name, template["Foundation"])

    daily_workouts: list[DailyWorkout] = []
    for i, day_template in enumerate(phase_template):
        workout = dict(day_template)

        workout = _apply_constraint_modifications(workout, constraints)
        workout = _apply_deload(workout, pain_count, fatigue_high)

        workout_type = workout["type"]
        blocks_data = WORKOUT_BLOCKS.get(workout_type, WORKOUT_BLOCKS["rest"])

        blocks = [
            WorkoutBlock(
                name=b["name"],
                category=b["category"],
                duration_minutes=b["duration_minutes"],
                description=b["description"],
            )
            for b in blocks_data
        ]

        safety_notes: list[str] = []
        if workout_type == "swim":
            safety_notes.append("Ensure supervised water environment. No breath-hold drills.")
        if pain_count > 0:
            safety_notes.append("Pain detected recently. Follow deload protocol.")
        if "shoulder_pain" in constraints and workout_type == "strength":
            safety_notes.append("Avoid overhead pressing. Focus on horizontal push/pull.")

        is_rest = workout_type == "rest"
        day_num = current_day + i
        if day_num > 90:
            day_num = 90

        daily_workouts.append(DailyWorkout(
            day_number=day_num,
            day_of_week=WEEKDAYS[i],
            workout_type=workout_type,
            title=workout["title"],
            intensity=workout["intensity"],
            blocks=blocks,
            is_rest_day=is_rest,
            safety_notes=safety_notes,
        ))

    # Taper adjustments for Yom Sayerot
    taper_factor = compute_taper_factor(current_day) if track_id == "yom_sayerot" else 1.0
    if taper_factor < 1.0:
        for dw in daily_workouts:
            if not dw.is_rest_day:
                for block in dw.blocks:
                    block.duration_minutes = max(5, int(block.duration_minutes * taper_factor))

    # Add cognitive drill for Hovlim after main workouts
    if track_id == "hovlim":
        drill_idx = (week_number - 1) % 4
        drill = get_cognitive_drill(drill_idx)
        for dw in daily_workouts:
            if any(b.category == "main" for b in dw.blocks) and not dw.is_rest_day:
                dw.blocks.append(WorkoutBlock(
                    name=f"Cognitive: {drill['name']}",
                    category="cooldown",
                    duration_minutes=max(1, drill["time_limit_seconds"] // 60),
                    description=drill["description"],
                ))

    # Water safety notes for Shayetet 13
    if track_id == "shayetet13":
        for dw in daily_workouts:
            water_warnings = get_water_safety_warnings(dw.workout_type)
            if water_warnings:
                dw.safety_notes.extend(water_warnings)

    adjustments: list[str] = []
    if pain_count > 0:
        adjustments.append(f"Deload active: {pain_count} pain flag(s) in last 14 days.")
    if fatigue_high:
        adjustments.append(f"High training load detected ({high_load_count} heavy sessions). Intensity capped.")
    if "pool_unavailable" in constraints:
        adjustments.append("Swim sessions replaced with aerobic alternatives (no pool access).")
    adjustments.extend(get_taper_adjustments(current_day, track_id))

    return WeeklyPlan(
        user_id=user_id,
        week_number=week_number,
        phase_name=phase_name,
        days=daily_workouts,
        adjustments=adjustments,
    )
