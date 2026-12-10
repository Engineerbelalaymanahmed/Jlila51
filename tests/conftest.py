"""Shared pytest fixtures for API and GUI tests."""

from __future__ import annotations

import os

# Must be set before any PySide6/Qt import happens anywhere in the test
# session -- lets the GUI test suite run with no real display attached.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from fastapi.testclient import TestClient

from api.dependencies import get_db
from api.main import app
from api.security import hash_key
from database.engine import get_engine, get_session_factory, init_db
from database.models import ApiKeyRecord
from utils.time_utils import utcnow

TEST_API_KEY = "test-key-123"


@pytest.fixture
def api_client(tmp_path):
    """A TestClient wired to a throwaway SQLite DB, with one active API key seeded."""
    engine = get_engine(f"sqlite:///{tmp_path}/test_api.db")
    init_db(engine)
    factory = get_session_factory(engine)

    def _override_get_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db

    db = factory()
    db.add(ApiKeyRecord(key_hash=hash_key(TEST_API_KEY), name="test", created_at=utcnow()))
    db.commit()
    db.close()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers() -> dict[str, str]:
    return {"X-API-Key": TEST_API_KEY}
