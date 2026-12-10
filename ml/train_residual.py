"""Experiment 2: predict the residual over a height/weight linear model.

The target is ``y - linear(height, weight[, gender])``. Image features
(frozen BMnet backbones, cached by ``train_head.py``) only have to explain
what height and weight cannot, so a model that learns nothing from the images
falls back to the linear baseline instead of doing worse than it.

Two residual learners are compared, each with and without gender:

* ``ridge``  closed-form ridge regression on standardized image features
* ``mlp``    the BMnet head shape, last layer zero-initialised, weight decay

Hyperparameters (ridge alpha, MLP epoch) are chosen on a validation split held
out **by person** from the training set; Test Sets A and B only report.

Usage
-----
    python ml/train_residual.py [--seeds 3]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from baseline_hw import mae_table
from eval_bmnet import ROOT
from torch import nn
from train_head import SPLITS, extract_features

ALPHAS = [1e1, 1e2, 1e3, 1e4, 1e5, 1e6]


def lin_design(d: dict, gender: bool) -> np.ndarray:
    """Intercept, height, weight and optionally gender."""
    cols = [np.ones(len(d["hw"])), d["hw"][:, 0], d["hw"][:, 1]]
    if gender:
        cols.append(d["male"].astype(float))
    return np.column_stack(cols)


def split_people(train: dict, seed: int) -> np.ndarray:
    """Return a boolean mask marking validation rows (10% of the people)."""
    rng = np.random.default_rng(seed)
    people = np.unique(train["subject"])
    val = set(rng.choice(people, size=len(people) // 10, replace=False))
    return np.array([s in val for s in train["subject"]])


def img_matrix(d: dict) -> np.ndarray:
    """Concatenate the front and side image features."""
    return np.concatenate([d["front"], d["side"]], axis=1)


def fit_ridge(x: np.ndarray, r: np.ndarray, alphas: list[float]) -> dict[float, np.ndarray]:
    """Solve ridge for several alphas at once through one SVD."""
    u, s, vt = np.linalg.svd(x, full_matrices=False)
    ut_r = u.T @ r
    return {a: vt.T @ ((s / (s**2 + a))[:, None] * ut_r) for a in alphas}


def run_ridge(feats: dict, gender: bool, seed: int) -> dict:
    """Fit the linear model plus ridge residual and report the tests."""
    train = feats["train"]
    val = split_people(train, seed)
    tr = {k: v[~val] for k, v in train.items()}
    va = {k: v[val] for k, v in train.items()}

    coef, *_ = np.linalg.lstsq(lin_design(tr, gender), tr["y"], rcond=None)
    mu, sd = img_matrix(tr).mean(0), img_matrix(tr).std(0) + 1e-6
    z = lambda d: (img_matrix(d) - mu) / sd  # noqa: E731
    resid = tr["y"] - lin_design(tr, gender) @ coef
    r_mu, r_sd = resid.mean(0), resid.std(0)
    weights = fit_ridge(z(tr), (resid - r_mu) / r_sd, ALPHAS)

    def predict(d: dict, w: np.ndarray) -> np.ndarray:
        return lin_design(d, gender) @ coef + (z(d) @ w) * r_sd + r_mu

    val_mae = {a: float(np.abs(predict(va, w) - va["y"]).mean()) for a, w in weights.items()}
    best = min(val_mae, key=val_mae.get)
    out = {"alpha": best, "val_mae": val_mae[best], "linear_only": {}}
    for split in ("testA", "testB"):
        d = feats[split]
        out[split] = mae_table(d["y"], predict(d, weights[best]))
        out["linear_only"][split] = mae_table(d["y"], lin_design(d, gender) @ coef)
    return out


def run_mlp(feats: dict, gender: bool, seed: int, epochs: int, lr: float, wd: float) -> dict:
    """Fit the linear model plus an MLP residual head and report the tests."""
    torch.manual_seed(seed)
    train = feats["train"]
    val = split_people(train, seed)
    tr = {k: v[~val] for k, v in train.items()}
    va = {k: v[val] for k, v in train.items()}

    coef, *_ = np.linalg.lstsq(lin_design(tr, gender), tr["y"], rcond=None)
    mu, sd = img_matrix(tr).mean(0), img_matrix(tr).std(0) + 1e-6
    resid = tr["y"] - lin_design(tr, gender) @ coef
    r_mu, r_sd = resid.mean(0), resid.std(0)

    def x_of(d: dict) -> torch.Tensor:
        return torch.tensor((img_matrix(d) - mu) / sd, dtype=torch.float32)

    head = nn.Sequential(
        nn.Dropout(0.5),
        nn.Linear(2560, 256),
        nn.ReLU(),
        nn.Dropout(0.5),
        nn.Linear(256, 14),
    )
    nn.init.zeros_(head[-1].weight)
    nn.init.zeros_(head[-1].bias)
    opt = torch.optim.AdamW(head.parameters(), lr=lr, weight_decay=wd)
    x_tr = x_of(tr)
    y_tr = torch.tensor((resid - r_mu) / r_sd, dtype=torch.float32)

    def predict(d: dict, x: torch.Tensor) -> np.ndarray:
        head.eval()
        with torch.no_grad():
            return lin_design(d, gender) @ coef + head(x).numpy() * r_sd + r_mu

    x_va = x_of(va)
    best, best_state, best_epoch = float("inf"), None, 0
    for epoch in range(epochs):
        head.train()
        perm = torch.randperm(len(x_tr))
        for i in range(0, len(perm), 64):
            idx = perm[i : i + 64]
            opt.zero_grad()
            nn.functional.mse_loss(head(x_tr[idx]), y_tr[idx]).backward()
            opt.step()
        mae = float(np.abs(predict(va, x_va) - va["y"]).mean())
        if mae < best:
            best, best_epoch = mae, epoch
            best_state = {k: v.clone() for k, v in head.state_dict().items()}
    head.load_state_dict(best_state)

    out = {"epoch": best_epoch, "val_mae": best}
    for split in ("testA", "testB"):
        d = feats[split]
        out[split] = mae_table(d["y"], predict(d, x_of(d)))
    return out


def main() -> None:
    """Run ridge and MLP residual models and print a summary."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=ROOT / "ml" / "data", type=Path)
    parser.add_argument("--weights", default=ROOT / "Backend" / "models" / "bmnet.pth", type=Path)
    parser.add_argument("--out", default=ROOT / "ml" / "runs" / "exp2_residual.json", type=Path)
    parser.add_argument("--seeds", default=3, type=int)
    parser.add_argument("--epochs", default=60, type=int)
    parser.add_argument("--lr", default=1e-3, type=float)
    parser.add_argument("--wd", default=1e-2, type=float)
    args = parser.parse_args()

    feats = {
        s: extract_features(args.data, args.weights, s, args.data / f"features_{s}.npz")
        for s in SPLITS
    }

    results: dict[str, list] = {}
    for gender in (False, True):
        tag = "g" if gender else "hw"
        for seed in range(args.seeds):
            r = run_ridge(feats, gender, seed)
            results.setdefault(f"ridge_{tag}", []).append(r)
            results.setdefault(f"linear_{tag}", []).append(
                {s: r["linear_only"][s] for s in ("testA", "testB")}
            )
            m = run_mlp(feats, gender, seed, args.epochs, args.lr, args.wd)
            results.setdefault(f"mlp_{tag}", []).append(m)
            print(
                f"{tag:3s} seed={seed} ridge(alpha={r['alpha']:.0e}) "
                f"A={r['testA']['mean']:.2f} B={r['testB']['mean']:.2f} | "
                f"mlp(epoch={m['epoch']}) A={m['testA']['mean']:.2f} B={m['testB']['mean']:.2f}",
                flush=True,
            )

    print("\nmean over seeds (± std) — test MAE in cm, per photo")
    for name, runs in results.items():
        a = np.array([r["testA"]["mean"] for r in runs])
        b = np.array([r["testB"]["mean"] for r in runs])
        print(f"{name:11s} A={a.mean():.2f}±{a.std():.2f}  B={b.mean():.2f}±{b.std():.2f}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
