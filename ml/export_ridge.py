"""Fit the linear + ridge-residual model and export it for the API.

Production path, end to end: BodyM silhouette -> ``crop_to_square`` ->
ImageNet-normalized tensor -> frozen BMnet backbones (from ``bmnet.pth``) ->
2560 features -> linear(height, weight[, gender]) + ridge residual.

Two variants are fitted and stored in one ``.npz``: ``g`` (with gender) and
``hw`` (height and weight only; the API uses it when gender is not male or
female). The ridge alpha is chosen on a validation split held out by person;
the final model is refitted on the whole training split. Test Sets A and B are
scored with the same ``RidgeResidualModel`` class the API uses.

The artifact is derived from BodyM (non-commercial) and is not committed.

Usage
-----
    python ml/export_ridge.py [--out Backend/models/ridge_v1.npz]
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
import torch
from baseline_hw import MEASURES, mae_table
from eval_bmnet import ROOT, load_bmnet_class
from preprocess import to_input
from train_finetune import lin_design, load_split

ALPHAS = [1e2, 1e3, 3e3, 1e4, 3e4, 1e5]
NAME = "ridge-v1"


def load_ridge_class():
    """Import ``RidgeResidualModel`` straight from its file (no app settings)."""
    path = ROOT / "Backend" / "app" / "services" / "ridge_model.py"
    spec = importlib.util.spec_from_file_location("ridge_model", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@torch.no_grad()
def backbone_features(model, imgs: np.ndarray, bs: int = 64) -> np.ndarray:
    """Return ``[N, 2560]`` front+side features for cropped masks ``[N, 2, S, S]``."""
    out = []
    for i in range(0, len(imgs), bs):
        chunk = imgs[i : i + bs]
        front = torch.from_numpy(np.stack([to_input(c[0]) for c in chunk]))
        side = torch.from_numpy(np.stack([to_input(c[1]) for c in chunk]))
        out.append(torch.cat([model.backbone_front(front), model.backbone_side(side)], 1).numpy())
        print(f"  features {min(i + bs, len(imgs))}/{len(imgs)}", end="\r", flush=True)
    print()
    return np.concatenate(out)


def get_split(model, data_dir: Path, split: str) -> dict:
    """Load a split with its image features (cached)."""
    d = load_split(data_dir, split)
    cache = data_dir / f"features_crop_{split}.npz"
    if cache.exists():
        d["feat"] = np.load(cache)["feat"]
    else:
        d["feat"] = backbone_features(model, d["imgs"])
        np.savez(cache, feat=d["feat"])
    del d["imgs"]
    return d


def fit(d: dict, gender: bool, alphas: list[float]) -> dict[float, dict]:
    """Fit the linear model and the ridge residual for several alphas (one SVD)."""
    x = lin_design(d, gender)
    lin, *_ = np.linalg.lstsq(x, d["y"].astype(np.float64), rcond=None)
    resid = d["y"] - x @ lin
    r_mu, r_sd = resid.mean(0), resid.std(0) + 1e-9
    mean, std = d["feat"].mean(0), d["feat"].std(0) + 1e-6
    z = (d["feat"] - mean) / std
    u, s, vt = np.linalg.svd(z, full_matrices=False)
    ut_r = u.T @ ((resid - r_mu) / r_sd)
    return {
        a: {"lin": lin, "w": vt.T @ ((s / (s**2 + a))[:, None] * ut_r), "r_mu": r_mu, "r_sd": r_sd}
        | {"mean": mean, "std": std}
        for a in alphas
    }


def predict_arrays(p: dict, d: dict, gender: bool) -> np.ndarray:
    """Vectorised prediction with fitted parameters ``p`` (for model selection)."""
    z = (d["feat"] - p["mean"]) / p["std"]
    return lin_design(d, gender) @ p["lin"] + (z @ p["w"]) * p["r_sd"] + p["r_mu"]


def main() -> None:
    """Fit, export and report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=ROOT / "ml" / "data", type=Path)
    parser.add_argument("--weights", default=ROOT / "Backend" / "models" / "bmnet.pth", type=Path)
    parser.add_argument("--out", default=ROOT / "Backend" / "models" / "ridge_v1.npz", type=Path)
    parser.add_argument("--seed", default=0, type=int)
    args = parser.parse_args()

    model = load_bmnet_class()(pretrained=False)
    model.load_state_dict(torch.load(args.weights, map_location="cpu"))
    model.eval()

    data = {s: get_split(model, args.data, s) for s in ("train", "testA", "testB")}
    train = data["train"]

    # Validation split held out by person, used only to choose alpha.
    rng = np.random.default_rng(args.seed)
    people = np.unique(train["subject"])
    val_people = set(rng.choice(people, size=len(people) // 10, replace=False))
    is_val = np.array([s in val_people for s in train["subject"]])
    sub = lambda d, m: {k: v[m] for k, v in d.items()}  # noqa: E731
    tr, va = sub(train, ~is_val), sub(train, is_val)

    arrays: dict[str, np.ndarray] = {}
    chosen: dict[str, float] = {}
    for variant, gender in (("g", True), ("hw", False)):
        cands = fit(tr, gender, ALPHAS)
        val_mae = {
            a: float(np.abs(predict_arrays(p, va, gender) - va["y"]).mean())
            for a, p in cands.items()
        }
        chosen[variant] = min(val_mae, key=val_mae.get)
        print(
            f"[{variant}] val MAE by alpha: "
            + ", ".join(f"{a:g}={m:.3f}" for a, m in val_mae.items())
        )
        final = fit(train, gender, [chosen[variant]])[chosen[variant]]
        arrays[f"{variant}_lin"] = final["lin"]
        arrays[f"{variant}_w"] = final["w"]
        arrays[f"{variant}_r_mu"] = final["r_mu"]
        arrays[f"{variant}_r_sd"] = final["r_sd"]
        # Image standardization is identical for both variants (all train rows).
        arrays["img_mean"], arrays["img_std"] = final["mean"], final["std"]

    meta = {
        "name": NAME,
        "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "measures": MEASURES,
        "alpha": chosen,
        "n_train_photos": int(len(train["y"])),
        "preprocessing": "crop_to_square(224, margin 0.05) + ImageNet normalization",
        "backbone": "MNASNet1_0 front/side from bmnet.pth",
        "backbone_sha256": hashlib.sha256(args.weights.read_bytes()).hexdigest(),
        "data": "BodyM train split (CC BY-NC 4.0, non-commercial)",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(args.out, meta=np.array(json.dumps(meta)), **arrays)

    # Score with the same class the API uses, from the file just written.
    ridge = load_ridge_class().RidgeResidualModel.from_npz(args.out)
    meta["test_mae_cm"] = {}
    for variant, use_gender in (("g", True), ("hw", False)):
        for split in ("testA", "testB"):
            d = data[split]
            preds = np.array(
                [
                    [
                        ridge.predict(
                            d["feat"][i],
                            d["hw"][i, 0],
                            d["hw"][i, 1],
                            ("male" if d["male"][i] else "female") if use_gender else None,
                        )[m]
                        for m in MEASURES
                    ]
                    for i in range(len(d["y"]))
                ]
            )
            meta["test_mae_cm"].setdefault(variant, {})[split] = mae_table(d["y"], preds)
    np.savez(args.out, meta=np.array(json.dumps(meta)), **arrays)

    print(f"\nwrote {args.out} ({args.out.stat().st_size / 1e6:.2f} MB)")
    print("test MAE in cm, per photo (API inference class)")
    for variant in ("g", "hw"):
        t = meta["test_mae_cm"][variant]
        print(
            f"  {variant:2s} A={t['testA']['mean']:.3f} B={t['testB']['mean']:.3f} "
            f"(alpha={chosen[variant]:g})"
        )


if __name__ == "__main__":
    main()
