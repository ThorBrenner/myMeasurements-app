import asyncio
import io

import numpy as np
import torch
from PIL import Image

from app.services.image_service import ImageService


def _png_bytes(mode: str = "RGB") -> bytes:
    buffer = io.BytesIO()
    Image.new(mode, (80, 160), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def test_process_image_returns_normalized_224_tensor(monkeypatch):
    service = ImageService()

    # Background removal downloads an ONNX model on first use, so replace it
    # with a fake that returns an RGBA image with a centered opaque body.
    def fake_remove_background(_image):
        rgba = np.zeros((160, 80, 4), dtype=np.uint8)
        rgba[20:140, 25:55, :3] = 255
        rgba[20:140, 25:55, 3] = 255
        return Image.fromarray(rgba, mode="RGBA")

    monkeypatch.setattr(service, "_remove_background", fake_remove_background)

    tensor = asyncio.run(service.process_image(_png_bytes()))

    assert isinstance(tensor, torch.Tensor)
    assert tensor.shape == (3, 224, 224)
    assert tensor.dtype == torch.float32
    # Black background and white body after ImageNet normalization.
    assert tensor.min() < -1.5
    assert tensor.max() > 2.0


def test_create_body_mask_is_binary_rgb():
    service = ImageService()
    rgba = np.zeros((10, 10, 4), dtype=np.uint8)
    rgba[2:8, 2:8, 3] = 255
    mask = service._create_body_mask(Image.fromarray(rgba, mode="RGBA"))
    values = np.unique(np.array(mask))
    assert set(values.tolist()) == {0, 255}
    assert mask.mode == "RGB"
