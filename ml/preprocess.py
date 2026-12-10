"""Silhouette preprocessing shared by training and the API.

This file is copied verbatim to ``Backend/app/services/silhouette.py``; a
backend test fails if the two copies differ. Edit it here and copy it over.

A binary body mask is cropped to the bounding box of the silhouette, padded
to a square with a small margin so the proportions are kept, and resized.
The old API path stretched the whole frame to 224x224, which distorts the
body and wastes most pixels on background.
"""

from __future__ import annotations

import numpy as np
import torch
from PIL import Image

SIZE = 224
MARGIN = 0.05
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def crop_to_square(mask: np.ndarray, size: int = SIZE, margin: float = MARGIN) -> np.ndarray:
    """Crop a silhouette to its bounding box and fit it in a ``size`` square.

    Parameters
    ----------
    mask : np.ndarray
        2-D array, any non-zero value above 127 counts as body.
    size : int, default 224
        Side of the output image.
    margin : float, default 0.05
        Empty border added around the box, as a fraction of its longer side.

    Returns
    -------
    np.ndarray
        ``uint8`` array of shape ``(size, size)``, 255 for body and 0 for
        background. A mask without body pixels returns an all-zero image.
    """
    ys, xs = np.nonzero(mask > 127)
    if len(ys) == 0:
        return np.zeros((size, size), dtype=np.uint8)
    box = (mask[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1] > 127).astype(np.uint8) * 255
    h, w = box.shape
    side = int(round(max(h, w) * (1 + 2 * margin)))
    canvas = np.zeros((side, side), dtype=np.uint8)
    top, left = (side - h) // 2, (side - w) // 2
    canvas[top : top + h, left : left + w] = box
    out = Image.fromarray(canvas).resize((size, size), Image.BILINEAR)
    return np.asarray(out, dtype=np.uint8)


def to_tensor(crop: np.ndarray) -> torch.Tensor:
    """Turn a cropped silhouette into the normalized 3-channel network input.

    Parameters
    ----------
    crop : np.ndarray
        ``uint8`` array ``(size, size)`` from :func:`crop_to_square`.

    Returns
    -------
    torch.Tensor
        ``float32`` tensor ``(3, size, size)`` normalized with ImageNet
        statistics.
    """
    x = torch.from_numpy(crop.astype(np.float32) / 255.0).unsqueeze(0).expand(3, -1, -1)
    mean = torch.tensor(IMAGENET_MEAN).view(3, 1, 1)
    std = torch.tensor(IMAGENET_STD).view(3, 1, 1)
    return ((x - mean) / std).contiguous()
