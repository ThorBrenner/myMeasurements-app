from pathlib import Path

import numpy as np
import pytest
import torch

from app.services.silhouette import SIZE, crop_to_square, to_tensor

ML_COPY = Path(__file__).resolve().parents[2] / "ml" / "preprocess.py"
API_COPY = Path(__file__).resolve().parents[1] / "app" / "services" / "silhouette.py"


@pytest.mark.skipif(not ML_COPY.exists(), reason="ml/ is not part of this checkout")
def test_api_copy_matches_the_training_copy():
    """The API and the training code must preprocess silhouettes identically."""
    assert API_COPY.read_bytes() == ML_COPY.read_bytes()


def test_crop_keeps_proportions_and_fills_the_square():
    mask = np.zeros((960, 720), dtype=np.uint8)
    mask[100:900, 300:420] = 255  # tall, narrow body
    crop = crop_to_square(mask)
    assert crop.shape == (SIZE, SIZE) and crop.dtype == np.uint8
    ys, xs = np.nonzero(crop)
    height, width = ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
    assert height > 0.85 * SIZE  # the box was scaled up to the square
    assert width / height == pytest.approx(120 / 800, abs=0.03)  # aspect preserved


def test_crop_is_independent_of_framing():
    body = np.zeros((960, 720), dtype=np.uint8)
    body[100:900, 300:420] = 255
    small = np.zeros((960, 720), dtype=np.uint8)
    small[400:600, 330:360] = 255  # same shape, five times smaller, elsewhere
    a, b = crop_to_square(body), crop_to_square(small)
    assert np.abs(a.astype(int) - b.astype(int)).mean() < 5


def test_empty_mask_gives_an_empty_crop():
    assert not crop_to_square(np.zeros((50, 50), dtype=np.uint8)).any()


def test_to_tensor_shape_and_normalization():
    crop = np.zeros((SIZE, SIZE), dtype=np.uint8)
    crop[:, :112] = 255
    tensor = to_tensor(crop)
    assert tensor.shape == (3, SIZE, SIZE) and tensor.dtype == torch.float32
    assert tensor[0, 0, 0] == pytest.approx((1 - 0.485) / 0.229)
    assert tensor[0, 0, -1] == pytest.approx(-0.485 / 0.229)
