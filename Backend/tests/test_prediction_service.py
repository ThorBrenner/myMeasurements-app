import asyncio

import numpy as np
import torch

from app.models.bmnet import BMnet
from app.services.prediction_service import PredictionService
from app.services.ridge_model import MEASURES, RidgeResidualModel


def _loaded_service(ridge_path):
    service = PredictionService()
    service.device = torch.device("cpu")
    torch.manual_seed(0)
    service.model = BMnet(pretrained=False).eval()
    service.ridge = RidgeResidualModel.from_npz(ridge_path)
    return service


def test_not_loaded_until_both_models_exist():
    service = PredictionService()
    assert not service.is_model_loaded()
    assert service.model_name == "not loaded"


def test_predict_uses_backbone_features_and_the_ridge_model(ridge_artifact):
    path, _ = ridge_artifact
    service = _loaded_service(path)
    front, side = torch.randn(3, 224, 224), torch.randn(3, 224, 224)

    result = asyncio.run(service.predict(front, side, 172.0, 68.0, gender="female"))

    with torch.no_grad():
        feats = torch.cat(
            [service.model.backbone_front(front[None]), service.model.backbone_side(side[None])], 1
        ).numpy()[0]
    expected = service.ridge.predict(feats, 172.0, 68.0, "female")
    assert list(result) == MEASURES
    assert np.allclose(
        [result[m] for m in MEASURES],
        [max(0.1, round(expected[m], 1)) for m in MEASURES],
        atol=0.06,
    )


def test_gender_changes_the_prediction(ridge_artifact):
    path, _ = ridge_artifact
    service = _loaded_service(path)
    front, side = torch.randn(3, 224, 224), torch.randn(3, 224, 224)
    male = asyncio.run(service.predict(front, side, 172.0, 68.0, gender="male"))
    other = asyncio.run(service.predict(front, side, 172.0, 68.0, gender="other"))
    assert male != other
