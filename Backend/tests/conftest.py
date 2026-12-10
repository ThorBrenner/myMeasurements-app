"""Shared pytest fixtures.

Environment variables are set before the application is imported because
``app.core.config`` reads them at import time. Tests use an in-memory SQLite
database and never touch PostgreSQL, the model weights or the network.
"""

import json
import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production"

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core import auth as core_auth  # noqa: E402
from app.core.consent import CONSENT_VERSION  # noqa: E402
from app.core.rate_limit import ALL_LIMITERS  # noqa: E402
from app.main import app  # noqa: E402
from app.models.database import Base  # noqa: E402


@pytest.fixture(autouse=True)
def reset_rate_limits():
    """Start every test with empty request counters."""
    for limiter in ALL_LIMITERS:
        limiter.reset()


@pytest.fixture()
def db_session():
    """Provide a fresh in-memory database for each test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session):
    """Return a TestClient whose database dependencies use ``db_session``."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[core_auth.get_db] = override_get_db
    # No ``with`` block: the startup hook (model loading) must not run.
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(client):
    """Register a user who consented to photo processing; return Bearer headers."""
    client.post(
        "/auth/register",
        json={"email": "ana@example.com", "name": "Ana", "password": "s3cret-pass"},
    )
    response = client.post(
        "/auth/login", json={"email": "ana@example.com", "password": "s3cret-pass"}
    )
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    client.post("/auth/me/consent", json={"version": CONSENT_VERSION}, headers=headers)
    return headers


@pytest.fixture()
def ridge_artifact(tmp_path):
    """Write a small synthetic ridge artifact and return ``(path, arrays)``."""
    rng = np.random.default_rng(0)
    arrays = {
        "img_mean": rng.normal(size=2560),
        "img_std": rng.uniform(0.5, 2.0, size=2560),
        "g_lin": rng.normal(size=(4, 14)),
        "g_w": rng.normal(scale=0.01, size=(2560, 14)),
        "g_r_mu": rng.normal(size=14),
        "g_r_sd": rng.uniform(0.5, 2.0, size=14),
        "hw_lin": rng.normal(size=(3, 14)),
        "hw_w": rng.normal(scale=0.01, size=(2560, 14)),
        "hw_r_mu": rng.normal(size=14),
        "hw_r_sd": rng.uniform(0.5, 2.0, size=14),
    }
    path = tmp_path / "ridge_test.npz"
    np.savez(path, meta=np.array(json.dumps({"name": "ridge-test"})), **arrays)
    return path, arrays
