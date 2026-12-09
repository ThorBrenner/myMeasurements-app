"""Silhouette preprocessing shared by training and (later) the API.

A binary body mask is cropped to the bounding box of the silhouette, padded
to a square with a small margin so the proportions are kept, and resized.
The old API path stretched the whole frame to 224x224, which distorts the
body and wastes most pixels on background.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

SIZE = 224
MARGIN = 0.05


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
