from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from app.constants import TRACKS


@dataclass
class Readiness:
    total: float
    running: float | None
    strength: float | None
    field: float | None
    water: float | None
    recovery: float | None
    fatigue_flag: bool
    recommended_intensity: str


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def score_time_metric(baseline: float, current: float, elite: float) -> float:
    if baseline <= elite:
        return clamp((baseline - current) / max(1, baseline * 0.2))
    return clamp((baseline - current) / (baseline - elite))


def score_rep_metric(baseline: float, current: float, elite: float) -> float:
    if elite <= baseline:
        return 1.0 if current >= elite else 0.0
    return clamp((current - baseline) / (elite - baseline))


def _training_load(sessions: list[Any], days: int = 14) -> tuple[float, float, int]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    total = 0.0
    weekly_high = 0
    pain_flags = 0
    for s in sessions:
        created_at = datetime.fromisoformat(s["created_at"])
        if created_at >= cutoff:
            load = float(s["duration_minutes"]) * float(s["rpe"])
            total += load
            if load >= 300:
                weekly_high += 1
            pain_flags += int(s["pain_flag"])
    return total, weekly_high, pain_flags


def compute_readiness(user: Any, baseline: dict[str, Any], checklist: Any | None, sessions: list[Any]) -> Readiness:
    track = TRACKS[user["track_id"]]
    benchmarks = track["benchmarks"]
    base_weights = track["weights"].copy()

    load_14d, high_load_14d, pain_14d = _training_load(sessions, days=14)
    progress_factor = clamp((load_14d / 1800.0) ** 0.7)

    fatigue_penalty = 0.0
    fatigue_flag = False
    if high_load_14d >= 5:
        fatigue_penalty += 0.08
        fatigue_flag = True
    if high_load_14d >= 8:
        fatigue_penalty += 0.08

    pain_penalty = min(0.35, pain_14d * 0.07)
    if pain_14d > 0:
        fatigue_flag = True

    running = score_time_metric(
        baseline["run_3k_seconds"],
        max(benchmarks["run_3k_seconds"], baseline["run_3k_seconds"] * (1 - 0.12 * progress_factor)),
        benchmarks["run_3k_seconds"],
    )

    pushups_current = baseline["pushups_max"] * (1 + 0.5 * progress_factor)
    pullups_current = baseline["pullups_max"] * (1 + 0.45 * progress_factor)
    strength = (
        score_rep_metric(baseline["pushups_max"], pushups_current, benchmarks["pushups_max"]) * 0.6
        + score_rep_metric(baseline["pullups_max"], pullups_current, benchmarks["pullups_max"]) * 0.4
    )

    field: float | None = None
    if "crawl_30m_seconds" in benchmarks:
        crawl_baseline = baseline.get("crawl_30m_seconds")
        field = (
            score_time_metric(
                crawl_baseline,
                max(benchmarks["crawl_30m_seconds"], crawl_baseline * (1 - 0.15 * progress_factor)),
                benchmarks["crawl_30m_seconds"],
            )
            if crawl_baseline
            else None
        )

    water: float | None = None
    if "swim_400m_seconds" in benchmarks:
        swim_baseline = baseline.get("swim_400m_seconds")
        tread_baseline = baseline.get("tread_water_seconds")
        if swim_baseline and tread_baseline:
            water_swim = score_time_metric(
                swim_baseline,
                max(benchmarks["swim_400m_seconds"], swim_baseline * (1 - 0.12 * progress_factor)),
                benchmarks["swim_400m_seconds"],
            )
            water_tread = score_rep_metric(
                tread_baseline,
                tread_baseline * (1 + 0.6 * progress_factor),
                benchmarks.get("tread_water_seconds", tread_baseline * 1.1),
            )
            water = (water_swim + water_tread) / 2

    checklist_completion = None
    if checklist:
        checklist_completion = sum(bool(checklist[k]) for k in ("sleep_done", "hydration_done", "mobility_done", "nutrition_done")) / 4

    recovery = clamp((checklist_completion or 0.0) - fatigue_penalty - pain_penalty) if checklist_completion is not None else None

    scores = {
        "running": running,
        "strength": strength,
        "field": field,
        "water": water,
        "recovery": recovery,
    }

    applicable_weights = {k: w for k, w in base_weights.items() if scores.get(k) is not None}
    weight_sum = sum(applicable_weights.values()) or 1.0

    total = sum(scores[k] * w for k, w in applicable_weights.items()) / weight_sum
    recommended_intensity = "LOW" if fatigue_flag else ("MODERATE" if total < 0.7 else "HIGH")

    return Readiness(
        total=total,
        running=running,
        strength=strength,
        field=field,
        water=water,
        recovery=recovery,
        fatigue_flag=fatigue_flag,
        recommended_intensity=recommended_intensity,
    )
