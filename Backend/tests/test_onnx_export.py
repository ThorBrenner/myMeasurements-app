"""The served ONNX features must equal the PyTorch ones (skipped without torch)."""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT = ROOT / "Backend" / "models" / "bmnet.pth"


@pytest.mark.skipif(not CHECKPOINT.exists(), reason="model weights not available")
def test_exported_features_match_pytorch(tmp_path, monkeypatch):
    torch = pytest.importorskip("torch")
    pytest.importorskip("onnx")
    ort = pytest.importorskip("onnxruntime")
    monkeypatch.syspath_prepend(str(ROOT / "ml"))
    from export_onnx import BMnet, Features, export

    model = BMnet(pretrained=False)
    model.load_state_dict(torch.load(CHECKPOINT, map_location="cpu"))
    model.eval()
    path = tmp_path / "backbones.onnx"
    export(model, path)
    sys.modules.pop("export_onnx", None)

    torch.manual_seed(0)
    front, side = torch.rand(2, 3, 224, 224), torch.rand(2, 3, 224, 224)
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    got = session.run(None, {"front": front.numpy(), "side": side.numpy()})[0]
    with torch.no_grad():
        expected = Features(model)(front, side).numpy()

    assert got.shape == (2, 2560)
    np.testing.assert_allclose(got, expected, atol=1e-4)
