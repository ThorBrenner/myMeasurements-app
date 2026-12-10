"""Experiment 1: normalization of inputs and targets for the BMnet head.

The BMnet backbones are frozen, so their features are computed once (using the
backbone weights stored in ``bmnet.pth``) and only the fully connected head is
retrained. Everything else is held fixed so the only change between runs is
the normalization:

* ``none``    height/weight and targets in raw units (what the shipped model does)
* ``inputs``  height/weight standardized
* ``all``     height/weight and targets standardized

Model selection uses a validation split held out **by person** from the
training set; Test Sets A and B are only used to report.

Usage
-----
    python ml/train_head.py [--seeds 3] [--epochs 80]
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch
from baseline_hw import mae_table
from eval_bmnet import ROOT, load_bmnet_class, load_image, load_rows
from torch import nn

SPLITS = ("train", "testA", "testB")


@torch.no_grad()
def extract_features(data_dir: Path, weights: Path, split: str, cache: Path) -> dict:
    """Return (and cache) frozen-backbone features for every photo of a split."""
    if cache.exists():
        z = np.load(cache)
        return {k: z[k] for k in z.files}

    model = load_bmnet_class()(pretrained=False)
    model.load_state_dict(torch.load(weights, map_location="cpu"))
    model.eval()

    rows = load_rows(data_dir, split)
    with (data_dir / split / "subject_to_photo_map.csv").open(newline="") as f:
        subj = {r["photo_id"]: r["subject_id"] for r in csv.DictReader(f)}
    with (data_dir / split / "hwg_metadata.csv").open(newline="") as f:
        meta = {r["subject_id"]: r["gender"] for r in csv.DictReader(f)}

    front, side = [], []
    for i in range(0, len(rows), 64):
        chunk = rows[i : i + 64]
        for view, out in (("mask", front), ("mask_left", side)):
            batch = torch.stack(
                [load_image(data_dir / split / view / f"{r['photo']}.png") for r in chunk]
            )
            backbone = model.backbone_front if view == "mask" else model.backbone_side
            out.append(backbone(batch).numpy())
        print(f"  {split}: {min(i + 64, len(rows))}/{len(rows)}", end="\r", flush=True)
    print()

    out = {
        "front": np.concatenate(front),
        "side": np.concatenate(side),
        "hw": np.array([[r["height"], r["weight"]] for r in rows], dtype=np.float32),
        "y": np.array([r["y"] for r in rows], dtype=np.float32),
        "subject": np.array([subj[r["photo"]] for r in rows]),
        "male": np.array([meta[subj[r["photo"]]] == "male" for r in rows]),
    }
    np.savez_compressed(cache, **out)
    return out


def make_head() -> nn.Sequential:
    """Build the same head as ``BMnet.fc``."""
    return nn.Sequential(
        nn.Linear(1280 * 2 + 2, 512),
        nn.ReLU(),
        nn.Dropout(0.5),
        nn.Linear(512, 256),
        nn.ReLU(),
        nn.Dropout(0.5),
        nn.Linear(256, 14),
    )


def run(feats: dict, mode: str, seed: int, epochs: int, lr: float, bs: int = 64):
    """Train one head and return (val MAE, test tables) at the best epoch."""
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    train = feats["train"]

    # Hold out 10% of the *people* for model selection.
    people = np.unique(train["subject"])
    val_people = set(rng.choice(people, size=len(people) // 10, replace=False))
    is_val = np.array([s in val_people for s in train["subject"]])

    def inputs(d, hw_mu, hw_sd):
        hw = d["hw"] if mode == "none" else (d["hw"] - hw_mu) / hw_sd
        return torch.tensor(
            np.concatenate([d["front"], d["side"], hw], axis=1), dtype=torch.float32
        )

    hw_mu, hw_sd = train["hw"][~is_val].mean(0), train["hw"][~is_val].std(0)
    y_mu, y_sd = train["y"][~is_val].mean(0), train["y"][~is_val].std(0)
    if mode != "all":
        y_mu, y_sd = np.zeros_like(y_mu), np.ones_like(y_sd)

    x_tr = inputs({k: v[~is_val] for k, v in train.items()}, hw_mu, hw_sd)
    y_tr = torch.tensor((train["y"][~is_val] - y_mu) / y_sd, dtype=torch.float32)
    x_val = inputs({k: v[is_val] for k, v in train.items()}, hw_mu, hw_sd)
    y_val = train["y"][is_val]

    def predict(model, x):
        model.eval()
        with torch.no_grad():
            return model(x).numpy() * y_sd + y_mu

    model = make_head()
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()
    best, best_state, best_epoch = float("inf"), None, 0
    for epoch in range(epochs):
        model.train()
        perm = torch.randperm(len(x_tr))
        for i in range(0, len(perm), bs):
            idx = perm[i : i + bs]
            opt.zero_grad()
            loss_fn(model(x_tr[idx]), y_tr[idx]).backward()
            opt.step()
        val_mae = float(np.abs(predict(model, x_val) - y_val).mean())
        if val_mae < best:
            best, best_epoch = val_mae, epoch
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_state)

    tests = {}
    for split in ("testA", "testB"):
        d = feats[split]
        tests[split] = mae_table(d["y"], predict(model, inputs(d, hw_mu, hw_sd)))
    return best, best_epoch, tests


def main() -> None:
    """Run every normalization mode over several seeds and print a summary."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=ROOT / "ml" / "data", type=Path)
    parser.add_argument("--weights", default=ROOT / "Backend" / "models" / "bmnet.pth", type=Path)
    parser.add_argument(
        "--out", default=ROOT / "ml" / "runs" / "exp1_normalization.json", type=Path
    )
    parser.add_argument("--seeds", default=3, type=int)
    parser.add_argument("--epochs", default=80, type=int)
    parser.add_argument("--lr", default=1e-3, type=float)
    args = parser.parse_args()

    feats = {
        s: extract_features(args.data, args.weights, s, args.data / f"features_{s}.npz")
        for s in SPLITS
    }

    results: dict[str, list] = {}
    for mode in ("none", "inputs", "all"):
        for seed in range(args.seeds):
            val, epoch, tests = run(feats, mode, seed, args.epochs, args.lr)
            results.setdefault(mode, []).append(
                {"seed": seed, "val_mae": val, "epoch": epoch, **tests}
            )
            print(
                f"{mode:7s} seed={seed} val={val:.2f} epoch={epoch:3d} "
                f"A={tests['testA']['mean']:.2f} B={tests['testB']['mean']:.2f}",
                flush=True,
            )

    print("\nmean over seeds (± std) — test MAE in cm")
    for mode, runs in results.items():
        a = np.array([r["testA"]["mean"] for r in runs])
        b = np.array([r["testB"]["mean"] for r in runs])
        print(f"{mode:7s} A={a.mean():.2f}±{a.std():.2f}  B={b.mean():.2f}±{b.std():.2f}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
