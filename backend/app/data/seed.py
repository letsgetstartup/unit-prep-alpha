"""Seed the database with exercise library and workout templates."""
from __future__ import annotations

import json
from contextlib import closing
from pathlib import Path

from app.db import get_conn, utcnow_iso

DATA_DIR = Path(__file__).parent


def seed_exercises() -> int:
    """Load exercises from JSON seed file. Returns count of inserted rows."""
    with closing(get_conn()) as conn:
        existing = conn.execute("SELECT COUNT(*) AS c FROM exercises").fetchone()["c"]
        if existing > 0:
            return 0

        seed_path = DATA_DIR / "exercises_seed.json"
        exercises = json.loads(seed_path.read_text())
        now = utcnow_iso()
        count = 0
        for ex in exercises:
            conn.execute(
                """INSERT INTO exercises(name, category, muscle_groups, cues, common_mistakes, safety_notes, media_url, timer_config_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    ex["name"],
                    ex["category"],
                    ex.get("muscle_groups", ""),
                    ex.get("cues", ""),
                    ex.get("common_mistakes", ""),
                    ex.get("safety_notes", ""),
                    ex.get("media_url", ""),
                    json.dumps(ex.get("timer_config", {})),
                    now,
                ),
            )
            count += 1
        conn.commit()
        return count


def seed_workout_templates() -> int:
    """Seed workout templates for all tracks and phases. Returns count."""
    from app.domain.plan_engine import TRACK_WEEKLY_TEMPLATES, WORKOUT_BLOCKS

    with closing(get_conn()) as conn:
        existing = conn.execute("SELECT COUNT(*) AS c FROM workout_templates").fetchone()["c"]
        if existing > 0:
            return 0

        now = utcnow_iso()
        count = 0
        for track_id, phases in TRACK_WEEKLY_TEMPLATES.items():
            for phase_name, days in phases.items():
                for day_template in days:
                    blocks = WORKOUT_BLOCKS.get(day_template["type"], WORKOUT_BLOCKS["rest"])
                    conn.execute(
                        """INSERT INTO workout_templates(track_id, phase, day_type, title, blocks_json, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)""",
                        (
                            track_id,
                            phase_name,
                            day_template["type"],
                            day_template["title"],
                            json.dumps(blocks),
                            now,
                        ),
                    )
                    count += 1
        conn.commit()
        return count


def seed_all() -> dict[str, int]:
    """Run all seed operations."""
    return {
        "exercises": seed_exercises(),
        "workout_templates": seed_workout_templates(),
    }
