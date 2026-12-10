import os

import numpy as np
import pytest

MODELS = os.path.join(os.path.dirname(__file__), "..", "models")
RIDGE = os.path.join(MODELS, "ridge_v1.npz")
FEATURES = os.path.join(MODELS, "backbones.onnx")


@pytest.mark.skipif(not os.path.exists(RIDGE), reason="ridge artifact not generated")
def test_ridge_artifact_contract():
    """The exported artifact has the shapes the API expects (run ml/export_ridge.py)."""
    from app.services.ridge_model import MEASURES, RidgeResidualModel

    model = RidgeResidualModel.from_npz(RIDGE)
    assert model.meta["measures"] == MEASURES
    out = model.predict(np.zeros(2560), 170.0, 70.0, "male")
    assert len(out) == 14 and all(np.isfinite(v) for v in out.values())


@pytest.mark.skipif(not os.path.exists(FEATURES), reason="ONNX model not exported")
def test_feature_model_contract():
    """The ONNX file takes the two views and returns 2560 features (ml/export_onnx.py)."""
    ort = pytest.importorskip("onnxruntime")
    session = ort.InferenceSession(FEATURES, providers=["CPUExecutionProvider"])
    image = np.zeros((1, 3, 224, 224), np.float32)
    assert session.run(None, {"front": image, "side": image})[0].shape == (1, 2560)
