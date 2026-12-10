from app.core.consent import CONSENT_VERSION
from app.models.user import User


def _register_and_login(client):
    credentials = {"email": "noconsent@example.com", "password": "s3cret-pass"}
    client.post("/auth/register", json={**credentials, "name": "N"})
    token = client.post("/auth/login", json=credentials).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _upload(client, headers):
    # Out-of-range height: a 422 proves the request got past the consent check.
    return client.post(
        "/measurements/upload-photos",
        data={"height": "20", "weight": "70"},
        files={"front_photo": ("f.png", b"x"), "side_photo": ("s.png", b"x")},
        headers=headers,
    )


def test_upload_requires_consent_and_consent_can_be_withdrawn(client, db_session):
    headers = _register_and_login(client)
    assert client.get("/auth/me", headers=headers).json()["has_photo_consent"] is False
    assert _upload(client, headers).status_code == 403

    granted = client.post("/auth/me/consent", json={"version": CONSENT_VERSION}, headers=headers)
    assert granted.status_code == 200 and granted.json()["has_photo_consent"] is True
    user = db_session.query(User).one()
    assert user.consent_version == CONSENT_VERSION and user.consented_at is not None
    assert _upload(client, headers).status_code == 422

    assert client.delete("/auth/me/consent", headers=headers).status_code == 204
    db_session.refresh(user)
    assert user.consent_version is None and user.consented_at is None
    assert _upload(client, headers).status_code == 403


def test_consent_to_an_outdated_text_is_refused(client):
    headers = _register_and_login(client)
    response = client.post("/auth/me/consent", json={"version": "2020-01-01"}, headers=headers)
    assert response.status_code == 409
    assert _upload(client, headers).status_code == 403


def test_consent_needs_a_token(client):
    assert client.post("/auth/me/consent", json={"version": CONSENT_VERSION}).status_code == 401
