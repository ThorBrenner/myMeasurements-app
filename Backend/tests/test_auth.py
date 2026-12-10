from jose import jwt

from app.core.config import settings
from app.models.measurements import BodyMeasurement
from app.models.user import User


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


def _delete_account(client, headers, password):
    return client.request("DELETE", "/auth/me", json={"password": password}, headers=headers)


def test_delete_account_removes_the_user_and_only_their_data(client, auth_headers, db_session):
    client.post(
        "/auth/register",
        json={"email": "keep@example.com", "name": "Keep", "password": "s3cret-pass"},
    )
    token = client.post(
        "/auth/login", json={"email": "keep@example.com", "password": "s3cret-pass"}
    ).json()["access_token"]
    other = {"Authorization": f"Bearer {token}"}
    client.post("/measurements/", json={"height_cm": 170.0}, headers=auth_headers)
    kept = client.post("/measurements/", json={"height_cm": 180.0}, headers=other).json()

    assert _delete_account(client, auth_headers, "s3cret-pass").status_code == 204

    assert [u.email for u in db_session.query(User)] == ["keep@example.com"]
    assert [m.id for m in db_session.query(BodyMeasurement)] == [kept["id"]]
    assert client.get("/auth/me", headers=auth_headers).status_code == 401


def test_delete_account_requires_the_password(client, auth_headers, db_session):
    assert _delete_account(client, auth_headers, "wrong-pass").status_code == 403
    assert db_session.query(User).count() == 1


def test_delete_account_requires_a_token(client):
    assert _delete_account(client, {}, "s3cret-pass").status_code == 401
