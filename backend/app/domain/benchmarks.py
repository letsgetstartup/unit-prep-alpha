"""Benchmark tracking: tier comparisons, history, and progress analysis."""
from __future__ import annotations

from typing import Any


BENCHMARK_TIERS = {
    "run_3k_seconds": {
        "label": "3000m Run",
        "unit": "seconds",
        "direction": "lower_is_better",
        "starter": 13 * 60 + 30,  # 13:30
        "solid": 12 * 60,          # 12:00
        "elite": 11 * 60 + 15,     # 11:15
    },
    "pushups_max": {
        "label": "Push-ups (max)",
        "unit": "reps",
        "direction": "higher_is_better",
        "starter": 35,
        "solid": 60,
        "elite": 80,
    },
    "pullups_max": {
        "label": "Pull-ups (max)",
        "unit": "reps",
        "direction": "higher_is_better",
        "starter": 6,
        "solid": 12,
        "elite": 20,
    },
    "crawl_30m_seconds": {
        "label": "30m Low Crawl",
        "unit": "seconds",
        "direction": "lower_is_better",
        "starter": 35,
        "solid": 28,
        "elite": 22,
    },
    "swim_400m_seconds": {
        "label": "400m Swim",
        "unit": "seconds",
        "direction": "lower_is_better",
        "starter": 9 * 60,      # 9:00
        "solid": 7 * 60 + 30,   # 7:30
        "elite": 6 * 60 + 30,   # 6:30
    },
    "tread_water_seconds": {
        "label": "Treading Water",
        "unit": "seconds",
        "direction": "higher_is_better",
        "starter": 5 * 60,     # 5:00
        "solid": 10 * 60,      # 10:00
        "elite": 20 * 60,      # 20:00
    },
}


def classify_tier(metric_key: str, value: float) -> str:
    """Classify a metric value into a tier: starter, solid, elite, or sub-starter."""
    tier = BENCHMARK_TIERS.get(metric_key)
    if not tier:
        return "unknown"

    if tier["direction"] == "lower_is_better":
        if value <= tier["elite"]:
            return "elite"
        elif value <= tier["solid"]:
            return "solid"
        elif value <= tier["starter"]:
            return "starter"
        else:
            return "sub-starter"
    else:
        if value >= tier["elite"]:
            return "elite"
        elif value >= tier["solid"]:
            return "solid"
        elif value >= tier["starter"]:
            return "starter"
        else:
            return "sub-starter"


def compute_progress(baseline: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """Compare current metrics against baseline and compute per-metric progress."""
    results = {}
    for key in BENCHMARK_TIERS:
        base_val = baseline.get(key)
        curr_val = current.get(key)
        if base_val is None or curr_val is None:
            continue

        tier_info = BENCHMARK_TIERS[key]
        base_tier = classify_tier(key, base_val)
        curr_tier = classify_tier(key, curr_val)

        if tier_info["direction"] == "lower_is_better":
            delta = base_val - curr_val
            pct_change = (delta / base_val) * 100 if base_val else 0
        else:
            delta = curr_val - base_val
            pct_change = (delta / base_val) * 100 if base_val else 0

        next_tier_target = None
        if curr_tier == "sub-starter":
            next_tier_target = {"tier": "starter", "value": tier_info["starter"]}
        elif curr_tier == "starter":
            next_tier_target = {"tier": "solid", "value": tier_info["solid"]}
        elif curr_tier == "solid":
            next_tier_target = {"tier": "elite", "value": tier_info["elite"]}

        results[key] = {
            "label": tier_info["label"],
            "baseline": base_val,
            "current": curr_val,
            "delta": round(delta, 1),
            "pct_change": round(pct_change, 1),
            "baseline_tier": base_tier,
            "current_tier": curr_tier,
            "improved": delta > 0,
            "next_tier_target": next_tier_target,
        }

    return results
