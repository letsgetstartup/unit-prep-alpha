# Unit Prep Alpha

Mobile-first web app + Python backend for pre-military fitness preparation across four IDF selection tracks: Sayeret Matkal, Shayetet 13, Hovlim, and Yom Sayerot.

**Important disclaimer:** This product is not affiliated with the IDF and does not guarantee acceptance.

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)
- [`docs/API.md`](docs/API.md)

## Tech Stack

- **Backend:** FastAPI + SQLite (WAL mode)
- **Frontend:** Mobile-first PWA (HTML/CSS/JS) served from FastAPI static files
- **Auth:** JWT tokens with bcrypt password hashing
- **Deployment:** Docker, Fly.io, Caddy reverse proxy

## Features

- **Tactical Profile** -- onboarding with baseline assessment across 4 tracks
- **Adaptive Plan Engine** -- 90-day periodized plans with track-specific templates, constraint modifiers, pain/fatigue deload
- **Interactive Workout Player** -- timers, intervals, pace calculator, RPE prompts, offline capability
- **Exercise Library** -- 24 seeded exercises with cues, safety notes, and structured workout templates
- **Operational Readiness** -- composite readiness score with subscores, trends, and milestones
- **Benchmark Tracking** -- periodic re-tests with Starter/Solid/Elite tier comparisons
- **Taper Logic** -- Yom Sayerot final-week volume decrease and PR lockout
- **Cognitive Drills** -- Hovlim post-workout decision tasks
- **Water Safety** -- Shayetet 13 supervision reminders, no breath-hold drills
- **Streaks and XP** -- daily training streaks, weekly compliance, XP rewards
- **Analytics** -- full event taxonomy with batch logging
- **Push Notifications** -- Web Push API with VAPID keys
- **PWA** -- installable, offline-capable with service worker and IndexedDB
- **i18n** -- English + Hebrew (RTL) support
- **Accessibility** -- WCAG AA: contrast, ARIA, reduced motion, 44px touch targets, keyboard nav
- **Social** -- leaderboard, cohort tracking, online count
- **Coach Mode** -- read-only athlete dashboards with link management
- **Nutrition Logging** -- daily protein, hydration, and calorie tracking
- **Admin Panel** -- system stats, user management, track distribution
- **Security** -- CSP, HSTS, rate limiting, security headers

## Quick Start

```bash
make setup
make dev
```

Open: http://127.0.0.1:8080

## Run with Docker

```bash
make docker-build
make docker-up
```

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `UPA_DB_PATH` | `backend/app/unit_prep_alpha.db` | SQLite database path |
| `UPA_STATIC_DIR` | `backend/app/static` | Frontend static files directory |
| `ALLOWED_ORIGINS` | `http://localhost:8080,...` | Comma-separated CORS origins |
| `UPA_RATE_LIMIT_REQUESTS` | `120` | Max requests per window |
| `UPA_RATE_LIMIT_WINDOW_SECONDS` | `60` | Rate limit window in seconds |
| `UPA_JWT_SECRET` | auto-generated | JWT signing secret |
| `UPA_JWT_ACCESS_EXPIRE_MINUTES` | `60` | Access token expiry |
| `UPA_JWT_REFRESH_EXPIRE_DAYS` | `30` | Refresh token expiry |
| `UPA_VAPID_PRIVATE_KEY` | (empty) | VAPID private key for push notifications |
| `UPA_VAPID_PUBLIC_KEY` | (empty) | VAPID public key |
| `UPA_VAPID_EMAIL` | `mailto:admin@...` | VAPID contact email |

## Development

```bash
make lint        # Ruff linter
make format      # Auto-format
make typecheck   # Mypy type checking
make test        # Run pytest (119 tests)
make smoke       # Smoke test against running server
```

## API Endpoints

### Core
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/onboarding` | Create user + baseline |
| `GET` | `/api/v1/user/{id}` | Get user profile |
| `DELETE` | `/api/v1/user/{id}` | Delete user |
| `GET` | `/api/v1/mission/{id}` | Today's training mission |
| `GET` | `/api/v1/checklist/{id}` | Get daily checklist |
| `POST` | `/api/v1/checklist` | Update daily checklist |
| `POST` | `/api/v1/session` | Log a training session |
| `GET` | `/api/v1/readiness/{id}` | Readiness score + subscores |
| `GET` | `/api/v1/plan/{id}` | 90-day plan overview |
| `GET` | `/api/v1/plan/{id}/week` | Adaptive weekly plan |

### Auth
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Register credentials (age-aware consent) |
| `POST` | `/api/v1/auth/login` | Login |
| `POST` | `/api/v1/auth/refresh` | Refresh tokens |
| `GET` | `/api/v1/auth/me` | Current user (requires token) |

### Exercises & Benchmarks
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/exercises` | List exercises |
| `GET` | `/api/v1/exercises/{id}` | Get exercise details |
| `GET` | `/api/v1/workout-templates` | List workout templates |
| `POST` | `/api/v1/benchmarks` | Record benchmark test |
| `GET` | `/api/v1/benchmarks/{id}` | Benchmark history + tiers |
| `GET` | `/api/v1/benchmark-tiers` | Tier definitions |

### Analytics & Progress
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/readiness/{id}/trends` | Readiness trends + milestones |
| `POST` | `/api/v1/events` | Log analytics event |
| `POST` | `/api/v1/events/batch` | Batch log events |
| `GET` | `/api/v1/streaks/{id}` | Get streak info |
| `POST` | `/api/v1/streaks/{id}/activity` | Record daily activity |
| `GET` | `/api/v1/compliance/{id}` | Weekly compliance |

### Social & Coach
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/social/leaderboard` | Leaderboard |
| `POST` | `/api/v1/coach/link` | Link coach to athlete |
| `GET` | `/api/v1/coach/athletes/{id}` | Coach's athlete summaries |
| `POST` | `/api/v1/nutrition/log` | Log nutrition |
| `GET` | `/api/v1/admin/stats` | System statistics |

### Special
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/cognitive-drill/{id}` | Hovlim cognitive drill |
| `GET` | `/api/v1/taper-status/{id}` | Yom Sayerot taper status |
| `GET` | `/api/v1/water-safety/{type}` | Water safety warnings |
| `GET` | `/api/v1/push/vapid-public-key` | VAPID public key |
| `POST` | `/api/v1/push/subscribe` | Subscribe for push |
| `GET` | `/api/v1/locales` | Available locales |
| `GET` | `/health` | Health check |

## Project Structure

```

## Contributing / Policies

- [`CONTRIBUTING.md`](CONTRIBUTING.md)
- [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md)
- [`SECURITY.md`](SECURITY.md)
- [`LICENSE`](LICENSE)
backend/
  app/
    config.py          # Environment config
    constants.py       # Track definitions, phases, safety rules
    db.py              # SQLite schema and connection
    main.py            # FastAPI app with middleware
    auth.py            # JWT + bcrypt authentication
    middleware.py       # Security headers, request logging
    logging_config.py   # Structured JSON logging
    models.py          # Pydantic request/response models
    domain/
      readiness.py     # Readiness score computation
      plan_engine.py   # Adaptive weekly plan generator
      taper.py         # Taper logic, cognitive drills, water safety
      benchmarks.py    # Tier classification and progress
      streaks.py       # Streak, XP, and compliance tracking
    routes/
      api.py           # Core API endpoints
      auth.py          # Auth endpoints
      exercises.py     # Exercise library endpoints
      benchmarks.py    # Benchmark tracking endpoints
      readiness_trends.py  # Readiness trends + milestones
      events.py        # Analytics event logging
      streaks.py       # Streak/XP endpoints
      push.py          # Push notification endpoints
      social.py        # Leaderboard and social features
      coach.py         # Coach mode endpoints
      nutrition.py     # Nutrition logging endpoints
      admin.py         # Admin panel endpoints
    data/
      exercises_seed.json   # Exercise library seed data
      seed.py              # Database seeder
    static/
      index.html       # PWA-enabled HTML shell
      styles.css       # Accessible dark tactical theme
      app.js           # Main application logic
      workout-player.js # Interactive workout player
      i18n.js          # Internationalization module
      sw.js            # Service worker (caching + push + sync)
      manifest.json    # PWA manifest
      locales/
        en.json        # English strings
        he.json        # Hebrew strings (RTL)
      icons/           # App icons (192px, 512px)
  tests/               # 119 tests across 12 test files
  scripts/
    dev.sh             # Development server
    smoke_test.sh      # Integration smoke test
  requirements.txt     # Python dependencies
```
