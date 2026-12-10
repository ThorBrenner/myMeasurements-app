import logging
import os
from typing import Dict, Optional

import numpy as np
import onnxruntime as ort
from starlette.concurrency import run_in_threadpool

from ..core.config import settings
from .ridge_model import MEASURES, RidgeResidualModel

logger = logging.getLogger(__name__)


class PredictionService:
    """Body measurement predictions.

    Image features come from the two frozen MNASNet backbones, exported to ONNX
    by ``ml/export_onnx.py`` and loaded from ``FEATURES_MODEL_PATH``; the
    measurements come from a linear + ridge-residual model (``ridge_model.py``)
    loaded from ``RIDGE_MODEL_PATH``.
    """

    def __init__(self):
        self.session: Optional[ort.InferenceSession] = None
        self.ridge: Optional[RidgeResidualModel] = None
        self.measurement_columns = list(MEASURES)

    async def initialize(self):
        """Load the backbones and the ridge model."""
        try:
            await self._load_model()
            logger.info("Prediction service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize prediction service: {e}")
            raise

    async def _load_model(self):
        """Load the feature extractor and the ridge artifact."""
        for path, script in (
            (settings.FEATURES_MODEL_PATH, "ml/export_onnx.py"),
            (settings.RIDGE_MODEL_PATH, "ml/export_ridge.py"),
        ):
            if not os.path.exists(path):
                raise FileNotFoundError(f"Model file not found at {path}; run {script}")
        try:
            self.session = ort.InferenceSession(
                settings.FEATURES_MODEL_PATH, providers=["CPUExecutionProvider"]
            )
            self.ridge = RidgeResidualModel.from_npz(settings.RIDGE_MODEL_PATH)
            logger.info(f"Loaded {settings.FEATURES_MODEL_PATH} and {self.ridge.name}")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            raise RuntimeError("Failed to load the prediction model") from e

    def is_model_loaded(self) -> bool:
        """Check if the feature extractor and the ridge model are loaded."""
        return self.session is not None and self.ridge is not None

    @property
    def model_name(self) -> str:
        """Name and version of the loaded measurement model."""
        return self.ridge.name if self.ridge is not None else "not loaded"

    async def predict(
        self,
        front_image: np.ndarray,
        side_image: np.ndarray,
        height: float,
        weight: float,
        gender: Optional[str] = None,
    ) -> Dict[str, float]:
        """Predict the 14 measurements in cm for one person, off the event loop.

        Parameters
        ----------
        front_image, side_image : np.ndarray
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
            self._predict_sync, front_image, side_image, height, weight, gender
        )

    def _predict_sync(
        self,
        front_image: np.ndarray,
        side_image: np.ndarray,
        height: float,
        weight: float,
        gender: Optional[str],
    ) -> Dict[str, float]:
        """Blocking body of :meth:`predict`."""
        try:
            if not self.is_model_loaded():
                raise RuntimeError("Model not loaded")

            features = self.session.run(
                None, {"front": front_image[None], "side": side_image[None]}
            )[0][0]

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
