from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

TEST_DB = "/tmp/upa_test.db"


@pytest.fixture(autouse=True)
def _fresh_db():
    """Remove and recreate the test database for every test."""
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    os.environ["UPA_DB_PATH"] = TEST_DB

    import importlib

    import app.config as cfg
    importlib.reload(cfg)

    import app.db as db_mod
    importlib.reload(db_mod)

    db_mod.init_db()

    from app.data.seed import seed_all
    seed_all()
    yield
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


@pytest.fixture()
def client():
    import importlib

    import app.main as main_mod
    importlib.reload(main_mod)
    return TestClient(main_mod.app)
