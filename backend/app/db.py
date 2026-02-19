from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone

from app.config import DB_PATH


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_iso_utc(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%f").replace(tzinfo=timezone.utc)


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    with closing(get_conn()) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS schema_version (
                version INTEGER PRIMARY KEY
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nickname TEXT NOT NULL,
                age INTEGER NOT NULL,
                track_id TEXT NOT NULL,
                target_date TEXT NOT NULL,
                constraints_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS baselines (
                user_id INTEGER PRIMARY KEY,
                baseline_json TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS checklist (
                user_id INTEGER PRIMARY KEY,
                sleep_done INTEGER NOT NULL,
                hydration_done INTEGER NOT NULL,
                mobility_done INTEGER NOT NULL,
                nutrition_done INTEGER NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                workout_type TEXT NOT NULL,
                duration_minutes INTEGER NOT NULL,
                rpe INTEGER NOT NULL,
                pain_flag INTEGER NOT NULL,
                notes TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_user_created
            ON sessions(user_id, created_at);

            CREATE TABLE IF NOT EXISTS credentials (
                user_id INTEGER PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_credentials_email
            ON credentials(email);

            CREATE TABLE IF NOT EXISTS exercises (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                muscle_groups TEXT NOT NULL DEFAULT '',
                cues TEXT NOT NULL DEFAULT '',
                common_mistakes TEXT NOT NULL DEFAULT '',
                safety_notes TEXT NOT NULL DEFAULT '',
                media_url TEXT NOT NULL DEFAULT '',
                timer_config_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS workout_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                track_id TEXT NOT NULL,
                phase TEXT NOT NULL,
                day_type TEXT NOT NULL,
                title TEXT NOT NULL,
                blocks_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_workout_templates_track_phase
            ON workout_templates(track_id, phase);

            CREATE TABLE IF NOT EXISTS benchmark_tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                test_date TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_benchmark_tests_user
            ON benchmark_tests(user_id, test_date);

            CREATE TABLE IF NOT EXISTS readiness_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                snapshot_date TEXT NOT NULL,
                total_score REAL NOT NULL,
                subscores_json TEXT NOT NULL,
                fatigue_flag INTEGER NOT NULL DEFAULT 0,
                recommended_intensity TEXT NOT NULL DEFAULT 'MODERATE',
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_readiness_snapshots_user
            ON readiness_snapshots(user_id, snapshot_date);

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                event_name TEXT NOT NULL,
                properties_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_events_user
            ON events(user_id, created_at);

            CREATE INDEX IF NOT EXISTS idx_events_name
            ON events(event_name, created_at);

            CREATE TABLE IF NOT EXISTS push_subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                endpoint TEXT NOT NULL UNIQUE,
                keys_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_push_subs_user
            ON push_subscriptions(user_id);

            CREATE TABLE IF NOT EXISTS leaderboard_cache (
                user_id INTEGER PRIMARY KEY,
                nickname TEXT NOT NULL,
                track_id TEXT NOT NULL,
                readiness_score REAL NOT NULL DEFAULT 0,
                streak_days INTEGER NOT NULL DEFAULT 0,
                total_xp INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS coach_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                coach_user_id INTEGER NOT NULL,
                athlete_user_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                FOREIGN KEY(coach_user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY(athlete_user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE(coach_user_id, athlete_user_id)
            );

            CREATE TABLE IF NOT EXISTS nutrition_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                log_date TEXT NOT NULL,
                protein_grams INTEGER NOT NULL DEFAULT 0,
                hydration_ml INTEGER NOT NULL DEFAULT 0,
                calories INTEGER NOT NULL DEFAULT 0,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_nutrition_user_date
            ON nutrition_logs(user_id, log_date);

            CREATE TABLE IF NOT EXISTS streaks (
                user_id INTEGER PRIMARY KEY,
                current_streak INTEGER NOT NULL DEFAULT 0,
                longest_streak INTEGER NOT NULL DEFAULT 0,
                total_xp INTEGER NOT NULL DEFAULT 0,
                last_activity_date TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )
        version = conn.execute("SELECT COALESCE(MAX(version), 0) AS version FROM schema_version").fetchone()["version"]
        if version == 0:
            conn.execute("INSERT INTO schema_version(version) VALUES (1)")
        conn.commit()
