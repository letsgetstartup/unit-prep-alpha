# Architecture

Unit Prep Alpha is a **mobile-first PWA** served by a **FastAPI** backend. It targets a simple deployment model (single service) while remaining modular and testable.

## High-level overview

- **Frontend**: Vanilla HTML/CSS/JS PWA in `backend/app/static/`
  - Service worker for caching + offline session queueing
  - IndexedDB for queued sessions and cached workouts
- **Backend**: FastAPI app in `backend/app/`
  - SQLite with WAL mode for safe concurrency in a single-node setup
  - Modular domains: readiness, plan engine, taper logic, streaks, benchmarks

## Request flow

```mermaid
sequenceDiagram
  participant UI as PWA_Frontend
  participant API as FastAPI_Backend
  participant DB as SQLite_DB

  UI->>API: POST /api/v1/onboarding
  API->>DB: INSERT users, baselines, checklist
  DB-->>API: OK
  API-->>UI: user_id

  UI->>API: GET /api/v1/plan/{user_id}/week
  API->>DB: SELECT user + recent sessions
  API-->>UI: WeeklyPlanResponse

  UI->>API: POST /api/v1/session
  API->>DB: INSERT sessions
  API-->>UI: StatusResponse
```

## Key modules

- `app/domain/plan_engine.py`: track templates + constraint modifiers + deload/taper adjustments
- `app/domain/readiness.py`: readiness score model and computation
- `app/domain/benchmarks.py`: tiering and progress computation
- `app/domain/streaks.py`: streak and XP calculations
- `app/domain/taper.py`: Yom Sayerot taper + Hovlim cognitive drills + water safety warnings

## Data model

SQLite tables are created in `app/db.py` during startup:

- `users`, `baselines`, `checklist`, `sessions`
- `credentials` (JWT auth)
- `exercises`, `workout_templates`
- `benchmark_tests`, `readiness_snapshots`
- `events` (analytics), `streaks`
- `push_subscriptions`
- `leaderboard_cache`, `coach_links`, `nutrition_logs`

## Security model

- JWT access/refresh tokens (passwords hashed via bcrypt)
- Per-IP rate limiting middleware for `/api/*`
- Security headers middleware: CSP, HSTS (HTTPS only), clickjacking protection, etc.

