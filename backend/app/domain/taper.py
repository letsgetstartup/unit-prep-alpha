"""Taper and special training logic.

- Yom Sayerot: final 7 days volume decrease 40-60%, lock out PR attempts,
  push sleep/recovery reminders.
- Hovlim: cognitive decision drills after workouts.
- Shayetet 13: water safety supervision reminders.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.db import parse_iso_utc


def compute_taper_factor(current_day: int, total_days: int = 90) -> float:
    """Return a volume multiplier (0.0-1.0) for taper.

    For Yom Sayerot: in final 7 days, volume decreases 40-60%.
    Linear taper from 0.6 at day 84 to 0.4 at day 90.
    """
    taper_start = total_days - 7
    if current_day < taper_start:
        return 1.0
    days_in_taper = current_day - taper_start
    return max(0.4, 0.6 - (days_in_taper / 7) * 0.2)


def is_taper_period(current_day: int, total_days: int = 90) -> bool:
    return current_day >= (total_days - 7)


def is_pr_locked(current_day: int, track_id: str, total_days: int = 90) -> bool:
    """PR attempts are locked in the final week for Yom Sayerot."""
    if track_id != "yom_sayerot":
        return False
    return is_taper_period(current_day, total_days)


def get_taper_adjustments(current_day: int, track_id: str) -> list[str]:
    """Get taper-specific adjustment messages."""
    adjustments = []
    if track_id == "yom_sayerot" and is_taper_period(current_day):
        factor = compute_taper_factor(current_day)
        adjustments.append(f"Taper active: volume at {int(factor * 100)}%. No PR attempts this week.")
        adjustments.append("Focus on sleep, nutrition, and mental preparation.")
    return adjustments


COGNITIVE_DRILLS = [
    {
        "id": "prioritize_tasks",
        "name": "Task Prioritization",
        "description": "You have 4 tasks to complete in 2 minutes. Rank them by importance and explain your reasoning.",
        "tasks": [
            "Radio check with base",
            "Treat a teammate's minor wound",
            "Secure the perimeter",
            "Report your position",
        ],
        "time_limit_seconds": 120,
    },
    {
        "id": "resource_allocation",
        "name": "Resource Allocation",
        "description": "You have limited supplies. Decide how to distribute them across 3 objectives.",
        "tasks": [
            "Assign water: 2L for a 4-hour march (3 people)",
            "Choose: carry extra ammo or extra food",
            "Decide rest schedule: 10 min every hour or 20 min every 2 hours",
        ],
        "time_limit_seconds": 90,
    },
    {
        "id": "quick_decision",
        "name": "Quick Decision Under Pressure",
        "description": "After fatigue, make rapid-fire decisions with limited information.",
        "tasks": [
            "Left path or right path? (Left is shorter but exposed)",
            "Wait for backup or proceed alone?",
            "Signal by radio or hand signal?",
            "Rest now or push to next checkpoint?",
        ],
        "time_limit_seconds": 60,
    },
    {
        "id": "communication_relay",
        "name": "Communication Relay",
        "description": "Receive a message, remember key details, and relay them accurately.",
        "tasks": [
            "Team Alpha at grid 342-891, requesting resupply by 1400",
            "Three wounded: two walking, one stretcher",
            "Enemy observed at bearing 270, distance 500m",
            "Relay all details from memory",
        ],
        "time_limit_seconds": 90,
    },
]


def get_cognitive_drill(drill_index: int = 0) -> dict[str, Any]:
    """Get a cognitive drill by index (cycles through available drills)."""
    return COGNITIVE_DRILLS[drill_index % len(COGNITIVE_DRILLS)]


def get_water_safety_warnings(workout_type: str) -> list[str]:
    """Return water safety warnings for Shayetet 13 swim sessions."""
    warnings = []
    swim_keywords = {"swim", "pool", "water", "tread"}
    if any(kw in workout_type.lower() for kw in swim_keywords):
        warnings.extend([
            "WATER SAFETY: Ensure a qualified supervisor is present.",
            "Never train alone in or near water.",
            "No breath-hold or underwater challenge drills.",
            "If you feel dizzy or disoriented, exit the water immediately.",
            "Stop the session if you experience any breathing difficulties.",
        ])
    return warnings
