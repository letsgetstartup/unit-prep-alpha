from __future__ import annotations

TRACKS = {
    "matkal": {
        "name": "Sayeret Matkal",
        "benchmarks": {
            "run_3k_seconds": 11 * 60 + 15,
            "pushups_max": 80,
            "pullups_max": 20,
            "crawl_30m_seconds": 22,
        },
        "weights": {"running": 0.35, "strength": 0.25, "field": 0.20, "recovery": 0.20},
    },
    "shayetet13": {
        "name": "Shayetet 13",
        "benchmarks": {
            "run_3k_seconds": 11 * 60 + 30,
            "pushups_max": 75,
            "pullups_max": 18,
            "swim_400m_seconds": 6 * 60 + 30,
            "tread_water_seconds": 20 * 60,
        },
        "weights": {"running": 0.25, "strength": 0.20, "field": 0.15, "water": 0.20, "recovery": 0.20},
    },
    "hovlim": {
        "name": "Hovlim",
        "benchmarks": {
            "run_3k_seconds": 11 * 60 + 45,
            "pushups_max": 70,
            "pullups_max": 16,
            "swim_400m_seconds": 7 * 60,
        },
        "weights": {"running": 0.30, "strength": 0.25, "field": 0.15, "water": 0.10, "recovery": 0.20},
    },
    "yom_sayerot": {
        "name": "Yom Sayerot",
        "benchmarks": {
            "run_3k_seconds": 11 * 60 + 20,
            "pushups_max": 80,
            "pullups_max": 20,
            "crawl_30m_seconds": 22,
        },
        "weights": {"running": 0.35, "strength": 0.25, "field": 0.20, "recovery": 0.20},
    },
}

PHASES = [
    {"name": "Foundation", "day_start": 1, "day_end": 28},
    {"name": "Power", "day_start": 29, "day_end": 56},
    {"name": "Peak", "day_start": 57, "day_end": 77},
    {"name": "Simulation + Taper", "day_start": 78, "day_end": 90},
]

DISALLOWED_WORKOUT_TERMS = {"breath-hold", "apnea", "underwater challenge", "underwater"}
