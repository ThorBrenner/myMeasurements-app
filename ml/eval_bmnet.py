"""Baseline 2: evaluate the shipped ``bmnet.pth`` on BodyM Test Sets A and B.

Reproduces the API path: the BodyM silhouette (``mask`` = front,
``mask_left`` = side) is converted to RGB, resized to 224x224 and normalized
with ImageNet statistics; height and weight enter as raw cm / kg. Reports the
mean absolute error (cm) per measurement, on the raw network output and after
the API's post-processing, one row per photo.

Usage
-----
    python ml/eval_bmnet.py [--data ml/data] [--weights Backend/models/bmnet.pth]
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from pathlib import Path

import numpy as np
import torch
from baseline_hw import MEASURES, _read, design, load_split, mae_table
from PIL import Image
from torchvision import transforms

ROOT = Path(__file__).resolve().parent.parent
TRANSFORM = transforms.Compose(
    [
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ]
)


def load_bmnet_class():
    """Import ``BMnet`` straight from its file (avoids the app's settings)."""
    path = ROOT / "Backend" / "app" / "models" / "bmnet.py"
    spec = importlib.util.spec_from_file_location("bmnet_module", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.BMnet


def post_process(pred: np.ndarray, height: np.ndarray) -> np.ndarray:
    """Mirror ``PredictionService._post_process_predictions`` (vectorised)."""
    out = np.maximum(pred, 0.1)
    h = MEASURES.index("height")
    out[:, h] = np.where(np.abs(out[:, h] - height) > 20, height, out[:, h])
    c, w = MEASURES.index("chest"), MEASURES.index("waist")
    swap = out[:, w] > out[:, c]
    out[swap, c], out[swap, w] = out[swap, w].copy(), out[swap, c].copy()
    return np.round(out, 1)


def load_rows(data_dir: Path, split: str) -> list[dict]:
    """One row per photo: subject labels plus the photo id."""
    meta = _read(data_dir / split / "hwg_metadata.csv")
    meas = _read(data_dir / split / "measurements.csv")
    rows = []
    with (data_dir / split / "subject_to_photo_map.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            s = r["subject_id"]
            if s in meta and s in meas:
                rows.append(
                    {
                        "photo": r["photo_id"],
                        "height": float(meta[s]["height_cm"]),
                        "weight": float(meta[s]["weight_kg"]),
                        "y": [float(meas[s][m]) for m in MEASURES],
                    }
                )
    return rows


def load_image(path: Path) -> torch.Tensor:
    """Load one silhouette as the API would feed it to the network."""
    return TRANSFORM(Image.open(path).convert("RGB"))


@torch.no_grad()
def predict(model, data_dir: Path, split: str, rows: list[dict], swap_views: bool, bs: int = 64):
    """Return raw network outputs for every row (optionally swapping the views)."""
    front_dir, side_dir = ("mask_left", "mask") if swap_views else ("mask", "mask_left")
    preds = []
    for i in range(0, len(rows), bs):
        chunk = rows[i : i + bs]
        front = torch.stack(
            [load_image(data_dir / split / front_dir / f"{r['photo']}.png") for r in chunk]
        )
        side = torch.stack(
            [load_image(data_dir / split / side_dir / f"{r['photo']}.png") for r in chunk]
        )
        hw = torch.tensor([[r["height"], r["weight"]] for r in chunk], dtype=torch.float32)
        preds.append(model((front, side, hw)).numpy())
    return np.concatenate(preds)


def main() -> None:
    """Evaluate the checkpoint on Test A and B and print/save the MAE tables."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=ROOT / "ml" / "data", type=Path)
    parser.add_argument("--weights", default=ROOT / "Backend" / "models" / "bmnet.pth", type=Path)
    parser.add_argument("--out", default=ROOT / "ml" / "runs" / "eval_bmnet.json", type=Path)
    args = parser.parse_args()

    model = load_bmnet_class()(pretrained=False)
    model.load_state_dict(torch.load(args.weights, map_location="cpu"))
    model.eval()

    # Height+weight linear baseline, scored per photo like the network so both
    # weigh each person by their number of photos.
    x_train, y_train = load_split(args.data, "train")
    coef, *_ = np.linalg.lstsq(design(x_train, False), y_train, rcond=None)

    results: dict[str, dict] = {}
    for split in ("testA", "testB"):
        rows = load_rows(args.data, split)
        y = np.array([r["y"] for r in rows])
        height = np.array([r["height"] for r in rows])
        for label, swap in (("as_api", False), ("views_swapped", True)):
            raw = predict(model, args.data, split, rows, swap)
            results.setdefault(split, {})[label] = {
                "raw": mae_table(y, raw),
                "post_processed": mae_table(y, post_process(raw.copy(), height)),
            }
        hw = np.array([[1.0, r["height"], r["weight"]] for r in rows])
        results[split]["hw_linear_per_photo"] = mae_table(y, hw @ coef)
        results[split]["n_photos"] = len(rows)
        print(f"\n{split} (n={len(rows)} photos) — MAE in cm")
        print(f"{'measure':20s}{'bmnet':>8s}{'post':>8s}{'swapped':>9s}{'h+w lin':>9s}")
        r = results[split]
        for m in MEASURES + ["mean"]:
            print(
                f"{m:20s}{r['as_api']['raw'][m]:8.2f}{r['as_api']['post_processed'][m]:8.2f}"
                f"{r['views_swapped']['raw'][m]:9.2f}{r['hw_linear_per_photo'][m]:9.2f}"
            )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
