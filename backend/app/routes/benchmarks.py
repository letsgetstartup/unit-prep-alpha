"""Benchmark test history and tier comparison endpoints."""
from __future__ import annotations

import json
from contextlib import closing
from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.db import get_conn, utcnow_iso
from app.domain.benchmarks import BENCHMARK_TIERS, classify_tier, compute_progress
from app.models import BaselineMetrics

router = APIRouter(prefix="/api/v1", tags=["benchmarks"])


class BenchmarkTestPayload(BaseModel):
    user_id: int
    test_date: date
    metrics: BaselineMetrics


class BenchmarkTestResponse(BaseModel):
    id: int
    user_id: int
    test_date: str
    metrics: dict
    tiers: dict


class BenchmarkHistoryResponse(BaseModel):
    user_id: int
    tests: list[BenchmarkTestResponse]
    progress: dict | None = None


class TierInfoResponse(BaseModel):
    tiers: dict


@router.post("/benchmarks", response_model=BenchmarkTestResponse)
def record_benchmark(payload: BenchmarkTestPayload) -> BenchmarkTestResponse:
    """Record a new benchmark test for a user."""
    with closing(get_conn()) as conn:
        user = conn.execute("SELECT id FROM users WHERE id=?", (payload.user_id,)).fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        metrics_dict = payload.metrics.model_dump(exclude_none=True)
        row_id = conn.execute(
            "INSERT INTO benchmark_tests(user_id, test_date, metrics_json, created_at) VALUES (?, ?, ?, ?)",
            (payload.user_id, payload.test_date.isoformat(), json.dumps(metrics_dict), utcnow_iso()),
        ).lastrowid
        conn.commit()

    tiers = {k: classify_tier(k, v) for k, v in metrics_dict.items() if k in BENCHMARK_TIERS}
    return BenchmarkTestResponse(
        id=row_id,
        user_id=payload.user_id,
        test_date=payload.test_date.isoformat(),
        metrics=metrics_dict,
        tiers=tiers,
    )


@router.get("/benchmarks/{user_id}", response_model=BenchmarkHistoryResponse)
def get_benchmarks(user_id: int) -> BenchmarkHistoryResponse:
    """Get benchmark test history with progress comparison."""
    with closing(get_conn()) as conn:
        user = conn.execute("SELECT id FROM users WHERE id=?", (user_id,)).fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        rows = conn.execute(
            "SELECT * FROM benchmark_tests WHERE user_id=? ORDER BY test_date ASC",
            (user_id,),
        ).fetchall()

        baseline_row = conn.execute(
            "SELECT baseline_json FROM baselines WHERE user_id=?", (user_id,)
        ).fetchone()

    tests = []
    for r in rows:
        metrics = json.loads(r["metrics_json"])
        tiers = {k: classify_tier(k, v) for k, v in metrics.items() if k in BENCHMARK_TIERS}
        tests.append(BenchmarkTestResponse(
            id=r["id"],
            user_id=r["user_id"],
            test_date=r["test_date"],
            metrics=metrics,
            tiers=tiers,
        ))

    progress = None
    if tests and baseline_row:
        baseline = json.loads(baseline_row["baseline_json"])
        latest = json.loads(rows[-1]["metrics_json"])
        progress = compute_progress(baseline, latest)

    return BenchmarkHistoryResponse(user_id=user_id, tests=tests, progress=progress)


@router.get("/benchmark-tiers", response_model=TierInfoResponse)
def get_tiers() -> TierInfoResponse:
    """Get the benchmark tier definitions."""
    return TierInfoResponse(tiers=BENCHMARK_TIERS)
