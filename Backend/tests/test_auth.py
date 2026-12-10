from jose import jwt

from app.core.config import settings


def test_register_login_and_me(client):
    created = client.post(
        "/auth/register",
        json={"email": "bia@example.com", "name": "Bia", "password": "s3cret-pass"},
    )
    assert created.status_code == 200
    assert "hashed_password" not in created.json()

    login = client.post("/auth/login", json={"email": "bia@example.com", "password": "s3cret-pass"})
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "bia@example.com"


def test_register_rejects_duplicate_email(client):
    payload = {"email": "dup@example.com", "name": "Dup", "password": "s3cret-pass"}
    assert client.post("/auth/register", json=payload).status_code == 200
    assert client.post("/auth/register", json=payload).status_code == 400


def test_login_rejects_wrong_password(client):
    client.post(
        "/auth/register",
        json={"email": "cris@example.com", "name": "Cris", "password": "right-pass"},
    )
    response = client.post(
        "/auth/login", json={"email": "cris@example.com", "password": "wrong-pass"}
    )
    assert response.status_code == 401


def test_protected_route_requires_token(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/measurements/").status_code == 401


def test_token_signed_with_configured_key(client, auth_headers):
    token = auth_headers["Authorization"].split()[1]
    claims = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    assert "sub" in claims and "exp" in claims


def test_token_signed_with_other_key_is_rejected(client, auth_headers):
    token = auth_headers["Authorization"].split()[1]
    claims = jwt.get_unverified_claims(token)
    forged = jwt.encode(claims, "another-key", algorithm=settings.ALGORITHM)
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401


def test_register_rejects_short_and_oversized_passwords(client):
    for password in ("1234567", "x" * 73):
        payload = {"email": "weak@example.com", "name": "Weak", "password": password}
        assert client.post("/auth/register", json=payload).status_code == 422


def test_login_with_oversized_password_is_rejected(client, auth_headers):
    response = client.post("/auth/login", json={"email": "ana@example.com", "password": "x" * 200})
    assert response.status_code == 401
