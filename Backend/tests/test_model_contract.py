import os

import numpy as np
import pytest
import torch

from app.models.bmnet import BMnet

CHECKPOINT = os.path.join(os.path.dirname(__file__), "..", "models", "bmnet.pth")


def test_forward_shapes_without_pretrained_download():
    model = BMnet(pretrained=False).eval()
    batch = (torch.zeros(2, 3, 224, 224), torch.zeros(2, 3, 224, 224), torch.zeros(2, 2))
    with torch.no_grad():
        output = model(batch)
    assert output.shape == (2, 14)
    assert len(model.measurement_columns) == 14


@pytest.mark.skipif(not os.path.exists(CHECKPOINT), reason="model weights not available")
def test_checkpoint_matches_architecture():
    """Guards against changing BMnet in a way that breaks the shipped weights."""
    model = BMnet(pretrained=False)
    state_dict = torch.load(CHECKPOINT, map_location="cpu")
    model.load_state_dict(state_dict)


RIDGE = os.path.join(os.path.dirname(__file__), "..", "models", "ridge_v1.npz")


@pytest.mark.skipif(not os.path.exists(RIDGE), reason="ridge artifact not generated")
def test_ridge_artifact_contract():
    """The exported artifact has the shapes the API expects (run ml/export_ridge.py)."""
    from app.services.ridge_model import MEASURES, RidgeResidualModel

    model = RidgeResidualModel.from_npz(RIDGE)
    assert model.meta["measures"] == MEASURES
    out = model.predict(np.zeros(2560), 170.0, 70.0, "male")
    assert len(out) == 14 and all(np.isfinite(v) for v in out.values())
