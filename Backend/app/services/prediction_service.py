import logging
import os
from typing import Dict, Optional

import torch
from starlette.concurrency import run_in_threadpool

from ..core.config import settings
from ..models.bmnet import BMnet
from .ridge_model import MEASURES, RidgeResidualModel

logger = logging.getLogger(__name__)


class PredictionService:
    """Body measurement predictions.

    Image features come from the frozen MNASNet backbones stored in
    ``bmnet.pth``; the measurements come from a linear + ridge-residual model
    (``ridge_model.py``) loaded from ``RIDGE_MODEL_PATH``. The fully connected
    head of BMnet is no longer used (see ``docs/07-ml-model.md``).
    """

    def __init__(self):
        self.model: Optional[BMnet] = None
        self.ridge: Optional[RidgeResidualModel] = None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.measurement_columns = list(MEASURES)
        logger.info(f"Using device: {self.device}")

    async def initialize(self):
        """Load the backbones and the ridge model."""
        try:
            await self._load_model()
            logger.info("Prediction service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize prediction service: {e}")
            raise

    async def _load_model(self):
        """Load the backbone weights and the ridge artifact."""
        for path in (settings.MODEL_PATH, settings.RIDGE_MODEL_PATH):
            if not os.path.exists(path):
                raise FileNotFoundError(f"Model file not found at {path}")
        try:
            # The checkpoint already holds the backbone weights, so skip the
            # ImageNet download.
            self.model = BMnet(pretrained=False).to(self.device)
            state_dict = torch.load(settings.MODEL_PATH, map_location=self.device)
            self.model.load_state_dict(state_dict)
            self.model.eval()
            self.ridge = RidgeResidualModel.from_npz(settings.RIDGE_MODEL_PATH)
            logger.info(f"Loaded backbones from {settings.MODEL_PATH} and {self.ridge.name}")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            raise RuntimeError("Failed to load the prediction model") from e

    def is_model_loaded(self) -> bool:
        """Check if the backbones and the ridge model are loaded."""
        return self.model is not None and self.ridge is not None

    @property
    def model_name(self) -> str:
        """Name and version of the loaded measurement model."""
        return self.ridge.name if self.ridge is not None else "not loaded"

    async def predict(
        self,
        front_tensor: torch.Tensor,
        side_tensor: torch.Tensor,
        height: float,
        weight: float,
        gender: Optional[str] = None,
    ) -> Dict[str, float]:
        """Predict the 14 measurements in cm for one person, off the event loop.

        Parameters
        ----------
        front_tensor, side_tensor : torch.Tensor
            Processed silhouettes ``(3, 224, 224)`` from ``ImageService``.
        height : float
            Height in cm.
        weight : float
            Weight in kg.
        gender : str, optional
            ``"male"`` or ``"female"`` uses the gender-aware model; anything
            else uses height and weight only.
        """
        return await run_in_threadpool(
            self._predict_sync, front_tensor, side_tensor, height, weight, gender
        )

    def _predict_sync(
        self,
        front_tensor: torch.Tensor,
        side_tensor: torch.Tensor,
        height: float,
        weight: float,
        gender: Optional[str],
    ) -> Dict[str, float]:
        """Blocking body of :meth:`predict`."""
        try:
            if not self.is_model_loaded():
                raise RuntimeError("Model not loaded")

            with torch.no_grad():
                front = self.model.backbone_front(front_tensor.unsqueeze(0).to(self.device))
                side = self.model.backbone_side(side_tensor.unsqueeze(0).to(self.device))
                features = torch.cat([front, side], dim=1).cpu().numpy()[0]

            raw = self.ridge.predict(features, height, weight, gender)
            return self._post_process_predictions(raw)

        except Exception as e:
            logger.error(f"Error making prediction: {e}")
            raise

    def _post_process_predictions(self, measurements: Dict[str, float]) -> Dict[str, float]:
        """Keep values positive and round to one decimal place.

        The old height override and the chest/waist swap were removed: they hid
        model errors and are not part of what was measured on BodyM.
        """
        return {key: round(max(0.1, value), 1) for key, value in measurements.items()}
