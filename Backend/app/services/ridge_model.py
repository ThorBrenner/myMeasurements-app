"""Linear + ridge-residual measurement model (numpy only).

The prediction is ``linear(height, weight[, gender]) + ridge(image features)``:
a linear model of the body proportions that height and weight explain, plus a
ridge regression on the (standardized) image features that corrects what they
cannot. See ``docs/07-ml-model.md`` for how it was fitted and measured.

The artifact is a ``.npz`` written by ``ml/export_ridge.py``. It holds two
variants: ``g`` (uses gender) and ``hw`` (height and weight only, used when the
gender is not male or female).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

MEASURES = [
    "ankle",
    "arm-length",
    "bicep",
    "calf",
    "chest",
    "forearm",
    "height",
    "hip",
    "leg-length",
    "shoulder-breadth",
    "shoulder-to-crotch",
    "thigh",
    "waist",
    "wrist",
]
N_FEATURES = 1280 * 2
VARIANTS = ("g", "hw")


def variant_for(gender: str | None) -> str:
    """Pick the model variant: ``g`` for male/female, otherwise ``hw``."""
    return "g" if (gender or "").strip().lower() in ("male", "female") else "hw"


def lin_row(height: float, weight: float, gender: str | None, variant: str) -> np.ndarray:
    """Design row of the linear model: intercept, height, weight[, is_male]."""
    row = [1.0, float(height), float(weight)]
    if variant == "g":
        row.append(1.0 if (gender or "").strip().lower() == "male" else 0.0)
    return np.array(row, dtype=np.float64)


class RidgeResidualModel:
    """Inference side of the linear + ridge-residual model."""

    def __init__(self, arrays: dict[str, np.ndarray], meta: dict):
        self.arrays = arrays
        self.meta = meta
        self.img_mean = arrays["img_mean"]
        self.img_std = arrays["img_std"]
        if self.img_mean.shape != (N_FEATURES,):
            raise ValueError(f"expected {N_FEATURES} image features, got {self.img_mean.shape}")

    @classmethod
    def from_npz(cls, path: str | Path) -> RidgeResidualModel:
        """Load an artifact written by ``ml/export_ridge.py``."""
        with np.load(path, allow_pickle=False) as z:
            arrays = {k: z[k] for k in z.files if k != "meta"}
            meta = json.loads(str(z["meta"]))
        return cls(arrays, meta)

    @property
    def name(self) -> str:
        """Model name and version recorded in the artifact."""
        return str(self.meta.get("name", "ridge"))

    def predict(
        self, features: np.ndarray, height: float, weight: float, gender: str | None = None
    ) -> dict[str, float]:
        """Predict the 14 measurements in cm.

        Parameters
        ----------
        features : np.ndarray
            Concatenated front and side backbone features, shape ``(2560,)``.
        height : float
            Height in cm.
        weight : float
            Weight in kg.
        gender : str, optional
            ``"male"`` or ``"female"`` selects the gender-aware variant; any
            other value (or ``None``) uses height and weight only.

        Returns
        -------
        dict[str, float]
            Measurement name (see ``MEASURES``) to centimetres, unrounded.
        """
        features = np.asarray(features, dtype=np.float64).reshape(-1)
        if features.shape != (N_FEATURES,):
            raise ValueError(f"expected {N_FEATURES} features, got {features.shape}")
        v = variant_for(gender)
        base = lin_row(height, weight, gender, v) @ self.arrays[f"{v}_lin"]
        z = (features - self.img_mean) / self.img_std
        resid = (z @ self.arrays[f"{v}_w"]) * self.arrays[f"{v}_r_sd"] + self.arrays[f"{v}_r_mu"]
        pred = base + resid
        return {m: float(pred[i]) for i, m in enumerate(MEASURES)}
