from __future__ import annotations

import os
import secrets
from pathlib import Path

APP_DIR = Path(__file__).parent
DEFAULT_DB = APP_DIR / "unit_prep_alpha.db"
DEFAULT_STATIC = APP_DIR / "static"

DB_PATH = Path(os.getenv("UPA_DB_PATH", str(DEFAULT_DB))).expanduser().resolve()
STATIC_DIR = Path(os.getenv("UPA_STATIC_DIR", str(DEFAULT_STATIC))).expanduser().resolve()

ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080").split(",")
    if origin.strip()
]

RATE_LIMIT_REQUESTS = int(os.getenv("UPA_RATE_LIMIT_REQUESTS", "120"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("UPA_RATE_LIMIT_WINDOW_SECONDS", "60"))

JWT_SECRET = os.getenv("UPA_JWT_SECRET", secrets.token_hex(32))

VAPID_PRIVATE_KEY = os.getenv("UPA_VAPID_PRIVATE_KEY", "")
VAPID_PUBLIC_KEY = os.getenv("UPA_VAPID_PUBLIC_KEY", "")
VAPID_CLAIMS_EMAIL = os.getenv("UPA_VAPID_EMAIL", "mailto:admin@unitprepalpha.com")
JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("UPA_JWT_ACCESS_EXPIRE_MINUTES", "60"))
JWT_REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("UPA_JWT_REFRESH_EXPIRE_DAYS", "30"))
