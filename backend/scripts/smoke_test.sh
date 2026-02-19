#!/usr/bin/env bash
set -euo pipefail
BASE_URL="${1:-http://127.0.0.1:8080}"

curl -sSf "$BASE_URL/health" >/dev/null
USER_ID=$(curl -sSf -X POST "$BASE_URL/api/v1/onboarding" \
  -H "Content-Type: application/json" \
  -d '{"nickname":"Test","age":17,"track_id":"matkal","target_date":"2026-05-10","constraints":["none"],"baseline":{"run_3k_seconds":780,"pushups_max":35,"pullups_max":6,"crawl_30m_seconds":35}}' | python -c 'import sys, json; print(json.load(sys.stdin)["user_id"])')

curl -sSf "$BASE_URL/api/v1/user/$USER_ID" >/dev/null
curl -sSf "$BASE_URL/api/v1/checklist/$USER_ID" >/dev/null
curl -sSf "$BASE_URL/api/v1/mission/$USER_ID" >/dev/null
curl -sSf "$BASE_URL/api/v1/readiness/$USER_ID" >/dev/null

echo "Smoke test passed for user $USER_ID"
