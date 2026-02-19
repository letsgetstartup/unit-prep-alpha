"""Unit tests for the readiness domain logic."""
from __future__ import annotations

from app.domain.readiness import clamp, compute_readiness, score_rep_metric, score_time_metric


def test_clamp_lower():
    assert clamp(-0.5) == 0.0


def test_clamp_upper():
    assert clamp(1.5) == 1.0


def test_clamp_middle():
    assert clamp(0.5) == 0.5


def test_score_time_improvement():
    score = score_time_metric(baseline=800, current=700, elite=675)
    assert 0.0 <= score <= 1.0
    assert score > 0


def test_score_time_no_improvement():
    score = score_time_metric(baseline=800, current=800, elite=675)
    assert score == 0.0


def test_score_time_already_elite():
    score = score_time_metric(baseline=670, current=660, elite=675)
    assert 0.0 <= score <= 1.0


def test_score_rep_improvement():
    score = score_rep_metric(baseline=35, current=50, elite=80)
    assert 0.0 < score < 1.0


def test_score_rep_no_improvement():
    score = score_rep_metric(baseline=35, current=35, elite=80)
    assert score == 0.0


def test_score_rep_elite_at_or_below_baseline():
    score = score_rep_metric(baseline=80, current=80, elite=80)
    assert score == 1.0


def _make_user(track_id="matkal"):
    return {"track_id": track_id}


def _make_baseline(**overrides):
    base = {
        "run_3k_seconds": 780,
        "pushups_max": 35,
        "pullups_max": 6,
        "crawl_30m_seconds": 35,
    }
    base.update(overrides)
    return base


def _make_checklist(sleep=1, hydration=1, mobility=1, nutrition=1):
    return {
        "sleep_done": sleep,
        "hydration_done": hydration,
        "mobility_done": mobility,
        "nutrition_done": nutrition,
    }


def test_compute_readiness_no_sessions():
    result = compute_readiness(
        user=_make_user(),
        baseline=_make_baseline(),
        checklist=_make_checklist(),
        sessions=[],
    )
    assert 0 <= result.total <= 1
    assert result.fatigue_flag is False
    assert result.recommended_intensity in ("LOW", "MODERATE", "HIGH")


def test_compute_readiness_no_checklist():
    result = compute_readiness(
        user=_make_user(),
        baseline=_make_baseline(),
        checklist=None,
        sessions=[],
    )
    assert result.recovery is None


def test_compute_readiness_water_track():
    baseline = _make_baseline(
        swim_400m_seconds=540,
        tread_water_seconds=600,
    )
    result = compute_readiness(
        user=_make_user(track_id="shayetet13"),
        baseline=baseline,
        checklist=_make_checklist(),
        sessions=[],
    )
    assert result.water is not None


def test_compute_readiness_water_track_missing_swim():
    baseline = _make_baseline()
    result = compute_readiness(
        user=_make_user(track_id="shayetet13"),
        baseline=baseline,
        checklist=_make_checklist(),
        sessions=[],
    )
    assert result.water is None
