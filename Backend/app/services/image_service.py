import io
import logging

import numpy as np
import torch
from PIL import Image, ImageOps
from rembg import remove

from .silhouette import crop_to_square, to_tensor

logger = logging.getLogger(__name__)

# Alpha above this value counts as body (BodyM masks are binary 0/255).
MASK_THRESHOLD = 127
# Alpha above this value counts as "something was segmented".
FOREGROUND_ALPHA = 10
# Among segmented pixels, the share that must be clearly body. A photo with no
# person (blank wall, landscape) yields a soft, uncertain matte (about 0.3 in a
# test), a real person a crisp one (about 0.9). Heuristic: tuned on two images
# only, see docs/07-ml-model.md.
MIN_MASK_CONFIDENCE = 0.6


class NoPersonFoundError(ValueError):
    """Raised when background removal leaves no silhouette in the photo."""


class ImageService:
    """Turn a user photo into the network input.

    Pipeline: EXIF orientation -> background removal (rembg) -> binary
    silhouette -> crop to the silhouette and pad to a square -> normalized
    tensor. The last two steps live in ``silhouette.py``, the same code the
    model was trained with.
    """

    async def process_image(self, image_data: bytes) -> torch.Tensor:
        """Process a photo.

        Parameters
        ----------
        image_data : bytes
            Raw image file bytes.

        Returns
        -------
        torch.Tensor
            Float tensor of shape ``(3, 224, 224)`` ready for the backbones.

        Raises
        ------
        NoPersonFoundError
            If no silhouette is found after removing the background.
        """
        try:
            crop = crop_to_square(self.extract_mask(image_data))
            if not crop.any():
                raise NoPersonFoundError("No person was found in the photo")
            return to_tensor(crop)
        except NoPersonFoundError:
            raise
        except Exception as e:
            logger.error(f"Error processing image: {e}")
            raise

    def segment(self, image_data: bytes) -> tuple[np.ndarray, float]:
        """Segment the photo and return ``(binary_mask, confidence)``.

        Unlike :meth:`extract_mask` this never rejects a photo; it is meant for
        tools that want to inspect or recalibrate the confidence threshold.
        """
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(image_data)))
        if image.mode != "RGB":
            image = image.convert("RGB")
        segmented = self._remove_background(image)
        return self._create_body_mask(segmented), self._mask_confidence(segmented)

    def extract_mask(self, image_data: bytes) -> np.ndarray:
        """Segment the person and return the full-frame binary silhouette.

        Parameters
        ----------
        image_data : bytes
            Raw image file bytes.

        Returns
        -------
        np.ndarray
            ``uint8`` array ``(H, W)`` of the oriented photo, 255 for body.

        Raises
        ------
        NoPersonFoundError
            If the segmentation is too uncertain to be a person.
        """
        mask, confidence = self.segment(image_data)
        if confidence < MIN_MASK_CONFIDENCE:
            raise NoPersonFoundError(
                "Could not clearly find a person in the photo. "
                "Use a plain background and show your full body."
            )
        return mask

    def _remove_background(self, image: Image.Image) -> Image.Image:
        """Remove the background and return an RGBA image (alpha = body)."""
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return Image.open(io.BytesIO(remove(buffer.getvalue())))

    def _mask_confidence(self, image: Image.Image) -> float:
        """Share of segmented pixels that are clearly body (1.0 = crisp matte)."""
        if image.mode != "RGBA":
            return 0.0
        alpha = np.asarray(image)[:, :, 3]
        segmented = int((alpha > FOREGROUND_ALPHA).sum())
        return 0.0 if segmented == 0 else float((alpha > MASK_THRESHOLD).sum()) / segmented

    def _create_body_mask(self, image: Image.Image) -> np.ndarray:
        """Return a binary ``uint8`` mask (255 = body) from the alpha channel."""
        if image.mode != "RGBA":
            raise ValueError("Background removal did not return an alpha channel")
        alpha = np.asarray(image)[:, :, 3]
        return np.where(alpha > MASK_THRESHOLD, 255, 0).astype(np.uint8)
