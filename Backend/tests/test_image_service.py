import asyncio
import io

import numpy as np
import pytest
import torch
from PIL import Image

from app.services.image_service import ImageService, NoPersonFoundError


def _png_bytes(mode: str = "RGB", size=(80, 160)) -> bytes:
    buffer = io.BytesIO()
    Image.new(mode, size, "white").save(buffer, format="PNG")
    return buffer.getvalue()


def _fake_remove(body_rows=(20, 140), body_cols=(25, 55)):
    """Fake background removal: RGBA image with a centered opaque body."""

    def remove_background(_image):
        rgba = np.zeros((160, 80, 4), dtype=np.uint8)
        rgba[body_rows[0] : body_rows[1], body_cols[0] : body_cols[1]] = 255
        return Image.fromarray(rgba, mode="RGBA")

    return remove_background


def test_process_image_returns_normalized_cropped_tensor(monkeypatch):
    service = ImageService()
    # Background removal downloads an ONNX model on first use, so fake it.
    monkeypatch.setattr(service, "_remove_background", _fake_remove())

    tensor = asyncio.run(service.process_image(_png_bytes()))

    assert isinstance(tensor, torch.Tensor)
    assert tensor.shape == (3, 224, 224)
    assert tensor.dtype == torch.float32
    # Black background and white body after ImageNet normalization.
    assert tensor.min() < -1.5
    assert tensor.max() > 2.0


def test_body_position_in_the_frame_does_not_matter(monkeypatch):
    service = ImageService()
    monkeypatch.setattr(service, "_remove_background", _fake_remove((20, 140), (25, 55)))
    a = asyncio.run(service.process_image(_png_bytes()))
    monkeypatch.setattr(service, "_remove_background", _fake_remove((60, 100), (35, 45)))
    b = asyncio.run(service.process_image(_png_bytes()))
    # Different framing, same body shape (30x120 vs 10x40): nearly the same input.
    assert (a - b).abs().mean() < 0.3


def test_photo_without_a_person_is_reported(monkeypatch):
    service = ImageService()
    monkeypatch.setattr(
        service,
        "_remove_background",
        lambda _image: Image.fromarray(np.zeros((160, 80, 4), dtype=np.uint8), mode="RGBA"),
    )
    with pytest.raises(NoPersonFoundError):
        asyncio.run(service.process_image(_png_bytes()))


def test_uncertain_matte_is_not_taken_for_a_person(monkeypatch):
    """A blank wall gives a soft matte from rembg; it must not produce measurements."""
    service = ImageService()
    soft = np.full((160, 80, 4), 100, dtype=np.uint8)  # alpha 100: segmented but unsure
    monkeypatch.setattr(
        service, "_remove_background", lambda _image: Image.fromarray(soft, mode="RGBA")
    )
    with pytest.raises(NoPersonFoundError):
        asyncio.run(service.process_image(_png_bytes()))


def test_extract_mask_returns_the_full_frame_binary_silhouette(monkeypatch):
    service = ImageService()
    monkeypatch.setattr(service, "_remove_background", _fake_remove())
    mask = service.extract_mask(_png_bytes())
    assert mask.shape == (160, 80) and mask.dtype == np.uint8
    assert set(np.unique(mask).tolist()) == {0, 255}
    assert mask[80, 40] == 255 and mask[5, 5] == 0


def test_segment_reports_confidence_without_rejecting(monkeypatch):
    service = ImageService()
    soft = np.full((160, 80, 4), 100, dtype=np.uint8)
    monkeypatch.setattr(
        service, "_remove_background", lambda _image: Image.fromarray(soft, mode="RGBA")
    )
    mask, confidence = service.segment(_png_bytes())  # no exception
    assert confidence == 0.0 and not mask.any()


def test_mask_confidence_values():
    service = ImageService()
    crisp = np.zeros((10, 10, 4), dtype=np.uint8)
    crisp[2:8, 2:8, 3] = 255
    assert service._mask_confidence(Image.fromarray(crisp, mode="RGBA")) == 1.0
    assert service._mask_confidence(Image.new("RGBA", (4, 4))) == 0.0
    assert service._mask_confidence(Image.new("RGB", (4, 4))) == 0.0


def test_create_body_mask_is_binary_from_alpha():
    service = ImageService()
    rgba = np.zeros((10, 10, 4), dtype=np.uint8)
    rgba[2:8, 2:8, 3] = 255
    rgba[0, 0, 3] = 100  # semi-transparent edge pixels are not body
    mask = service._create_body_mask(Image.fromarray(rgba, mode="RGBA"))
    assert mask.dtype == np.uint8
    assert set(np.unique(mask).tolist()) == {0, 255}
    assert mask[0, 0] == 0 and mask[5, 5] == 255


def test_mask_requires_an_alpha_channel():
    with pytest.raises(ValueError):
        ImageService()._create_body_mask(Image.new("RGB", (4, 4)))
