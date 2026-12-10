import asyncio

import numpy as np

from app.services.prediction_service import PredictionService
from app.services.ridge_model import MEASURES, RidgeResidualModel


class FakeSession:
    """Stands in for the ONNX session: features depend on the two images."""

    def run(self, _outputs, inputs):
        assert inputs["front"].shape == inputs["side"].shape == (1, 3, 224, 224)
        halves = [np.full(1280, inputs[k].mean(), np.float32) for k in ("front", "side")]
        return [np.concatenate(halves)[None]]


def _loaded_service(ridge_path):
    service = PredictionService()
    service.session = FakeSession()
    service.ridge = RidgeResidualModel.from_npz(ridge_path)
    return service


def _images():
    rng = np.random.default_rng(0)
    return [rng.random((3, 224, 224), dtype=np.float32) for _ in range(2)]


def test_not_loaded_until_both_models_exist():
    service = PredictionService()
    assert not service.is_model_loaded()
    assert service.model_name == "not loaded"


def test_predict_uses_backbone_features_and_the_ridge_model(ridge_artifact):
    path, _ = ridge_artifact
    service = _loaded_service(path)
    front, side = _images()

    result = asyncio.run(service.predict(front, side, 172.0, 68.0, gender="female"))

    features = FakeSession().run(None, {"front": front[None], "side": side[None]})[0][0]
    expected = service.ridge.predict(features, 172.0, 68.0, "female")
    assert list(result) == MEASURES
    assert result == {m: round(max(0.1, expected[m]), 1) for m in MEASURES}


def test_gender_changes_the_prediction(ridge_artifact):
    path, _ = ridge_artifact
    service = _loaded_service(path)
    front, side = _images()
    male = asyncio.run(service.predict(front, side, 172.0, 68.0, gender="male"))
    other = asyncio.run(service.predict(front, side, 172.0, 68.0, gender="other"))
    assert male != other
