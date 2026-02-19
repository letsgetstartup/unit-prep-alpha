# API

Base URL: `/api/v1`

## Core

- `POST /onboarding`
- `GET /user/{user_id}`
- `DELETE /user/{user_id}`
- `GET /mission/{user_id}`
- `POST /session`
- `GET /checklist/{user_id}`
- `POST /checklist`
- `GET /readiness/{user_id}`
- `GET /readiness/{user_id}/trends`
- `GET /plan/{user_id}`
- `GET /plan/{user_id}/week`

## Auth

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `GET /auth/me`

## Exercises

- `GET /exercises`
- `GET /exercises/{exercise_id}`
- `GET /workout-templates`
- `GET /workout-templates/{template_id}`

## Benchmarks

- `POST /benchmarks`
- `GET /benchmarks/{user_id}`
- `GET /benchmark-tiers`

## Analytics

- `POST /events`
- `POST /events/batch`
- `GET /events/{user_id}`
- `GET /events-summary/{user_id}`

## Streaks and compliance

- `GET /streaks/{user_id}`
- `POST /streaks/{user_id}/activity`
- `GET /compliance/{user_id}`

## Push

- `GET /push/vapid-public-key`
- `POST /push/subscribe`
- `DELETE /push/unsubscribe`
- `GET /push/subscriptions/{user_id}`
- `POST /push/send`

## Special logic

- `GET /cognitive-drill/{user_id}`
- `GET /taper-status/{user_id}`
- `GET /water-safety/{workout_type}`

## Social / Coach / Nutrition / Admin

- `POST /social/leaderboard/refresh`
- `GET /social/leaderboard`
- `GET /social/online-count`
- `POST /coach/link`
- `GET /coach/athletes/{coach_user_id}`
- `DELETE /coach/link/{link_id}`
- `POST /nutrition/log`
- `GET /nutrition/history/{user_id}`
- `GET /nutrition/summary/{user_id}`
- `GET /admin/stats`
- `GET /admin/users`
- `GET /admin/track-distribution`

