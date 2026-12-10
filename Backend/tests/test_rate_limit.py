import pytest
from fastapi import HTTPException

from app.core import rate_limit
from app.core.config import settings


def test_limiter_blocks_over_the_limit_and_recovers(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(rate_limit.time, "monotonic", lambda: clock[0])
    limiter = rate_limit.RateLimiter(limit=2, window=60)
    limiter.check("a")
    limiter.check("a")

    with pytest.raises(HTTPException) as refused:
        limiter.check("a")
    assert refused.value.status_code == 429
    assert refused.value.headers["Retry-After"] == "60"
    limiter.check("b")  # keys are independent

    clock[0] += 61
    limiter.check("a")
    assert "b" not in limiter._hits  # idle keys are forgotten


def test_limiter_can_be_disabled(monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", False)
    limiter = rate_limit.RateLimiter(limit=1, window=60)
    limiter.check("a")
    limiter.check("a")


def test_repeated_logins_are_refused(client):
    credentials = {"email": "nobody@example.com", "password": "wrong-password"}
    codes = [client.post("/auth/login", json=credentials).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]


def test_registration_is_limited(client):
    codes = [
        client.post(
            "/auth/register",
            json={"email": f"u{i}@example.com", "name": "U", "password": "s3cret-pass"},
        ).status_code
        for i in range(11)
    ]
    assert codes == [200] * 10 + [429]


def test_upload_limit_is_per_user_and_needs_a_token(client, auth_headers, monkeypatch):
    monkeypatch.setattr(rate_limit.upload_limiter, "limit", 1)
    form = {"height": "20", "weight": "70"}  # rejected early with 422, still counted
    files = {"front_photo": ("f.png", b"x"), "side_photo": ("s.png", b"x")}

    def upload(headers):
        return client.post("/measurements/upload-photos", data=form, files=files, headers=headers)

    assert upload({}).status_code == 401
    assert upload(auth_headers).status_code == 422
    assert upload(auth_headers).status_code == 429
