from __future__ import annotations

import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import ALLOWED_ORIGINS, RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW_SECONDS, STATIC_DIR
from app.data.seed import seed_all
from app.db import init_db
from app.logging_config import setup_logging
from app.middleware import RequestLoggingMiddleware, SecurityHeadersMiddleware
from app.routes.admin import router as admin_router
from app.routes.api import router as api_router
from app.routes.auth import router as auth_router
from app.routes.benchmarks import router as benchmarks_router
from app.routes.coach import router as coach_router
from app.routes.events import router as events_router
from app.routes.exercises import router as exercises_router
from app.routes.nutrition import router as nutrition_router
from app.routes.push import router as push_router
from app.routes.readiness_trends import router as readiness_trends_router
from app.routes.social import router as social_router
from app.routes.streaks import router as streaks_router

_hits: dict[str, deque[float]] = defaultdict(deque)


@asynccontextmanager
async def lifespan(application: FastAPI):
    init_db()
    seed_all()
    yield


setup_logging()

app = FastAPI(title="Unit Prep Alpha API", version="1.0.0", lifespan=lifespan)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        client = request.client.host if request.client else "unknown"
        now = time.time()
        window_start = now - RATE_LIMIT_WINDOW_SECONDS
        q = _hits[client]
        while q and q[0] < window_start:
            q.popleft()
        if len(q) >= RATE_LIMIT_REQUESTS:
            return JSONResponse(status_code=429, content={"detail": "Too many requests"})
        q.append(now)
    return await call_next(request)


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(admin_router)
app.include_router(api_router)
app.include_router(auth_router)
app.include_router(benchmarks_router)
app.include_router(coach_router)
app.include_router(events_router)
app.include_router(exercises_router)
app.include_router(nutrition_router)
app.include_router(push_router)
app.include_router(readiness_trends_router)
app.include_router(social_router)
app.include_router(streaks_router)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/locales")
def list_locales():
    return {"locales": ["en", "he"], "default": "en"}
