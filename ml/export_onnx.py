"""Export the two image backbones of ``bmnet.pth`` to ONNX for the API.

The API only needs the image features (the measurements come from the ridge
model), so serving them through onnxruntime removes PyTorch from production.
Needs ``torch``, ``torchvision`` and ``onnx``.

Usage
-----
    python ml/export_onnx.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
from bmnet import BMnet
from torch import nn

ROOT = Path(__file__).resolve().parent.parent


class Features(nn.Module):
    """Front and side features of BMnet, concatenated.

    Parameters
    ----------
    model : BMnet
        Network holding the two backbones.
    """

    def __init__(self, model: BMnet):
        super().__init__()
        self.front = model.backbone_front
        self.side = model.backbone_side

    def forward(self, front: torch.Tensor, side: torch.Tensor) -> torch.Tensor:
        """Return ``[N, 2560]`` features for two ``[N, 3, 224, 224]`` batches."""
        return torch.cat([self.front(front), self.side(side)], dim=1)


def export(model: BMnet, path: Path) -> None:
    """Write the feature extractor of ``model`` to ``path``.

    Parameters
    ----------
    model : BMnet
        Network with the weights to export.
    path : pathlib.Path
        Destination ``.onnx`` file.
    """
    image = torch.zeros(1, 3, 224, 224)
    torch.onnx.export(
        Features(model).eval(),
        (image, image),
        str(path),
        input_names=["front", "side"],
        output_names=["features"],
        dynamic_axes={
            "front": {0: "batch"},
            "side": {0: "batch"},
            "features": {0: "batch"},
        },
        opset_version=17,
    )


def main() -> None:
    """Export the checkpoint named on the command line."""
    models = ROOT / "Backend" / "models"
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--checkpoint", type=Path, default=models / "bmnet.pth")
    parser.add_argument("--out", type=Path, default=models / "backbones.onnx")
    args = parser.parse_args()

    model = BMnet(pretrained=False)
    model.load_state_dict(torch.load(args.checkpoint, map_location="cpu"))
    export(model, args.out)
    print(f"wrote {args.out} ({args.out.stat().st_size / 2**20:.1f} MB)")


if __name__ == "__main__":
    main()
