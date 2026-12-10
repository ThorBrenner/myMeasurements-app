import io

import numpy as np
from PIL import Image

from app.routers import measurements as measurements_router


def _other_user_headers(client):
    client.post(
        "/auth/register",
        json={"email": "other@example.com", "name": "Other", "password": "s3cret-pass"},
    )
    token = client.post(
        "/auth/login", json={"email": "other@example.com", "password": "s3cret-pass"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_crud_roundtrip(client, auth_headers):
    created = client.post(
        "/measurements/",
        json={"height_cm": 175.0, "weight_kg": 70.0, "chest_cm": 95.0},
        headers=auth_headers,
    )
    assert created.status_code == 200
    measurement_id = created.json()["id"]

    listed = client.get("/measurements/", headers=auth_headers).json()
    assert [m["id"] for m in listed] == [measurement_id]

    updated = client.put(
        f"/measurements/{measurement_id}",
        json={"chest_cm": 96.5},
        headers=auth_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["chest_cm"] == 96.5

    assert client.delete(f"/measurements/{measurement_id}", headers=auth_headers).status_code == 200
    assert client.get(f"/measurements/{measurement_id}", headers=auth_headers).status_code == 404


def test_users_cannot_access_each_others_measurements(client, auth_headers):
    created = client.post("/measurements/", json={"height_cm": 170.0}, headers=auth_headers).json()
    other = _other_user_headers(client)

    assert client.get("/measurements/", headers=other).json() == []
    assert client.get(f"/measurements/{created['id']}", headers=other).status_code == 404
    assert client.delete(f"/measurements/{created['id']}", headers=other).status_code == 404


def _png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 128), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def test_upload_photos_saves_predicted_measurements(client, auth_headers, monkeypatch):
    """The upload route wires image processing, prediction and persistence together."""

    async def fake_process_image(_data: bytes) -> np.ndarray:
        return np.zeros((3, 224, 224), np.float32)

    calls = {}

    async def fake_predict(_front, _side, _height, _weight, gender=None):
        calls["gender"] = gender
        return {
            "chest": 98.1,
            "waist": 82.0,
            "hip": 99.0,
            "thigh": 58.0,
            "bicep": 31.0,
            "ankle": 22.0,
            "arm-length": 60.0,
            "calf": 37.0,
            "forearm": 27.0,
            "leg-length": 80.0,
            "shoulder-breadth": 42.0,
            "shoulder-to-crotch": 65.0,
            "wrist": 16.5,
        }

    monkeypatch.setattr(measurements_router.image_service, "process_image", fake_process_image)
    monkeypatch.setattr(measurements_router.prediction_service, "predict", fake_predict)
    monkeypatch.setattr(measurements_router.prediction_service, "is_model_loaded", lambda: True)

    response = client.post(
        "/measurements/upload-photos",
        data={"height": "175", "weight": "70", "gender": "female"},
        files={
            "front_photo": ("front.png", _png_bytes(), "image/png"),
            "side_photo": ("side.png", _png_bytes(), "image/png"),
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    saved = response.json()["measurement"]
    assert saved["chest_cm"] == 98.1
    assert saved["wrist_cm"] == 16.5
    assert saved["height_cm"] == 175.0
    assert calls["gender"] == "female"
    assert response.json()["model"]["used_gender"] is True


def _upload(client, headers, **data):
    return client.post(
        "/measurements/upload-photos",
        data=data,
        files={
            "front_photo": ("front.png", _png_bytes(), "image/png"),
            "side_photo": ("side.png", _png_bytes(), "image/png"),
        },
        headers=headers,
    )


def test_upload_rejects_out_of_range_height_and_weight(client, auth_headers):
    r = _upload(client, auth_headers, height="20", weight="70")
    assert r.status_code == 422 and "Height" in r.json()["detail"]
    r = _upload(client, auth_headers, height="175", weight="5")
    assert r.status_code == 422 and "Weight" in r.json()["detail"]


def test_upload_without_a_person_returns_422(client, auth_headers, monkeypatch):
    from app.services.image_service import NoPersonFoundError

    async def no_person(_data):
        raise NoPersonFoundError("No person was found in the photo")

    monkeypatch.setattr(measurements_router.image_service, "process_image", no_person)
    r = _upload(client, auth_headers, height="175", weight="70", gender="male")
    assert r.status_code == 422
    assert "No person" in r.json()["detail"]


def test_manual_measurement_persists_every_field(client, auth_headers):
    fields = list(measurements_router.schemas.BodyMeasurementCreate.model_fields)
    payload = {name: float(i + 1) for i, name in enumerate(fields)}

    created = client.post("/measurements/", json=payload, headers=auth_headers).json()

    assert {name: created[name] for name in fields} == payload


def test_upload_rejects_oversized_photo(client, auth_headers, monkeypatch):
    monkeypatch.setattr(measurements_router.settings, "MAX_IMAGE_SIZE", 10)
    r = _upload(client, auth_headers, height="175", weight="70")
    assert r.status_code == 413


def test_upload_rejects_a_file_that_is_not_an_image(client, auth_headers):
    r = client.post(
        "/measurements/upload-photos",
        data={"height": "175", "weight": "70"},
        files={
            "front_photo": ("front.png", b"not an image", "image/png"),
            "side_photo": ("side.png", b"not an image", "image/png"),
        },
        headers=auth_headers,
    )
    assert r.status_code == 422


def test_upload_failure_does_not_leak_internal_details(client, auth_headers, monkeypatch):
    async def broken(_data):
        raise RuntimeError("secret path /srv/models")

    monkeypatch.setattr(measurements_router.image_service, "process_image", broken)
    r = _upload(client, auth_headers, height="175", weight="70")
    assert r.status_code == 500
    assert r.json()["detail"] == "Error processing photos"
