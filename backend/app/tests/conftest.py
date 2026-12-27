"""Shared pytest fixtures using an isolated SQLite test database.

Production and default config remain strictly PostgreSQL-first; these fixtures
override DATABASE_URL only inside pytest so full relational, transactional,
migration, API, and WebSocket tests run cleanly without external services.
"""

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

# Disable background simulator loop inside deterministic unit/integration tests
os.environ["SIMULATOR_ENABLED"] = "false"
os.environ["REDIS_URL"] = ""
os.environ["GEMINI_API_KEY"] = ""
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-krikbuzz-live-automated-tests-only-123456"

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.session import Base, get_engine, get_session_factory, reset_db_caches
from app.main import app
from app.models.entities import User
from app.services.rate_limit import chat_rate_limiter
from app.simulator.engine import ensure_demo_match


@pytest.fixture()
def test_db_path(tmp_path: Path) -> Path:
    return tmp_path / "test_krikbuzz.db"


@pytest.fixture()
def client(test_db_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{test_db_path.as_posix()}")
    monkeypatch.setenv("SIMULATOR_ENABLED", "false")
    monkeypatch.setenv("REDIS_URL", "")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-krikbuzz-live-automated-tests-only-123456")

    get_settings.cache_clear()
    reset_db_caches()
    chat_rate_limiter.reset()

    engine = get_engine()
    Base.metadata.create_all(bind=engine)

    with get_session_factory()() as db:
        ensure_demo_match(db, "demo")

    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    get_settings.cache_clear()
    reset_db_caches()


@pytest.fixture()
def db_session(client: TestClient) -> Generator[Session, None, None]:
    _ = client
    with get_session_factory()() as db:
        yield db


@pytest.fixture()
def fan_auth(client: TestClient) -> dict:
    resp = client.post(
        "/api/auth/signup",
        json={"email": "fan1@example.com", "password": "password123", "name": "Priya Fan"},
    )
    assert resp.status_code == 201
    data = resp.json()
    return {"token": data["token"], "user": data["user"], "headers": {"Authorization": f"Bearer {data['token']}"}}


@pytest.fixture()
def fan2_auth(client: TestClient) -> dict:
    resp = client.post(
        "/api/auth/signup",
        json={"email": "fan2@example.com", "password": "password123", "name": "Arjun Fan"},
    )
    assert resp.status_code == 201
    data = resp.json()
    return {"token": data["token"], "user": data["user"], "headers": {"Authorization": f"Bearer {data['token']}"}}


@pytest.fixture()
def admin_auth(client: TestClient, db_session: Session) -> dict:
    admin = User(
        name="Admin Operator",
        email="admin@example.com",
        password_hash=hash_password("adminpass123"),
        role="admin",
    )
    db_session.add(admin)
    db_session.commit()

    resp = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "adminpass123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["user"]["role"] == "admin"
    return {"token": data["token"], "user": data["user"], "headers": {"Authorization": f"Bearer {data['token']}"}}
