"""Experiment 3: fine-tune two MNASNet backbones on cropped silhouettes.

Builds on experiment 2: the network predicts the *residual* over a linear
model of height, weight (and optionally gender), so it can never be much worse
than that baseline. New here:

* silhouettes are cropped to their bounding box and padded to a square
  (``preprocess.crop_to_square``) instead of stretched to 224x224;
* the ImageNet-pretrained backbones can be fine-tuned (``--freeze`` keeps them
  frozen, for a like-for-like check against experiment 2);
* optional GPU augmentation that mimics mask defects (small affine jitter and
  erosion/dilation).

Model selection uses a validation split held out **by person** from the
training set; Test Sets A and B are only evaluated once, at the best epoch.

Usage
-----
    python train_finetune.py --name unfrozen_aug --aug
    python train_finetune.py --smoke --no-pretrained     # quick CPU check
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from baseline_hw import MEASURES, mae_table
from PIL import Image
from preprocess import SIZE, crop_to_square
from torch import nn
from torchvision.models import MNASNet1_0_Weights, mnasnet1_0

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


# ---------------------------------------------------------------- data
def _read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _load_crop(path: Path) -> np.ndarray:
    return crop_to_square(np.asarray(Image.open(path).convert("L")))


def load_split(data_dir: Path, split: str, limit: int | None = None) -> dict:
    """Load one split as arrays (cropped front/side masks, scalars, targets).

    Cropped masks are cached in ``crops_<split>.npz`` so repeated runs skip the
    PNG decoding.
    """
    meta = {r["subject_id"]: r for r in _read_csv(data_dir / split / "hwg_metadata.csv")}
    meas = {r["subject_id"]: r for r in _read_csv(data_dir / split / "measurements.csv")}
    photos = [
        r
        for r in _read_csv(data_dir / split / "subject_to_photo_map.csv")
        if r["subject_id"] in meta
    ]
    if limit:
        photos = photos[:limit]

    cache = data_dir / f"crops_{split}_{SIZE}.npz"
    ids = [r["photo_id"] for r in photos]
    if cache.exists() and not limit:
        z = np.load(cache)
        imgs = z["imgs"]
        assert list(z["ids"]) == ids, "cache out of date; delete it"
    else:
        with ThreadPoolExecutor(8) as pool:
            front = list(
                pool.map(_load_crop, [data_dir / split / "mask" / f"{i}.png" for i in ids])
            )
            side = list(
                pool.map(_load_crop, [data_dir / split / "mask_left" / f"{i}.png" for i in ids])
            )
        imgs = np.stack([np.stack(front), np.stack(side)], axis=1)  # [N, 2, S, S]
        if not limit:
            np.savez(cache, imgs=imgs, ids=np.array(ids))

    subj = [r["subject_id"] for r in photos]
    return {
        "imgs": imgs,
        "hw": np.array(
            [[float(meta[s]["height_cm"]), float(meta[s]["weight_kg"])] for s in subj], np.float32
        ),
        "male": np.array([meta[s]["gender"] == "male" for s in subj]),
        "y": np.array([[float(meas[s][m]) for m in MEASURES] for s in subj], np.float32),
        "subject": np.array(subj),
    }


def subset(d: dict, mask: np.ndarray) -> dict:
    """Select rows of a split dict with a boolean mask."""
    return {k: v[mask] for k, v in d.items()}


def lin_design(d: dict, gender: bool) -> np.ndarray:
    """Intercept, height, weight and optionally gender."""
    cols = [np.ones(len(d["hw"])), d["hw"][:, 0], d["hw"][:, 1]]
    if gender:
        cols.append(d["male"].astype(float))
    return np.column_stack(cols)


# ---------------------------------------------------------------- model
class Net(nn.Module):
    """Two MNASNet backbones plus a head that predicts a standardized residual."""

    def __init__(self, n_scalars: int, pretrained: bool = True, freeze: bool = False):
        super().__init__()
        weights = MNASNet1_0_Weights.DEFAULT if pretrained else None
        self.front = mnasnet1_0(weights=weights)
        self.side = mnasnet1_0(weights=weights)
        self.front.classifier = nn.Identity()
        self.side.classifier = nn.Identity()
        self.freeze = freeze
        if freeze:
            for p in [*self.front.parameters(), *self.side.parameters()]:
                p.requires_grad = False
        self.head = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(1280 * 2 + n_scalars, 256),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(256, len(MEASURES)),
        )
        nn.init.zeros_(self.head[-1].weight)
        nn.init.zeros_(self.head[-1].bias)
        self.register_buffer("mean", torch.tensor(IMAGENET_MEAN).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor(IMAGENET_STD).view(1, 3, 1, 1))

    def train(self, mode: bool = True):
        """Keep frozen backbones in eval mode so BatchNorm stats stay fixed."""
        super().train(mode)
        if self.freeze:
            self.front.eval()
            self.side.eval()
        return self

    def _prep(self, x: torch.Tensor) -> torch.Tensor:
        return (x.expand(-1, 3, -1, -1) - self.mean) / self.std

    def forward(self, front: torch.Tensor, side: torch.Tensor, scalars: torch.Tensor):
        """Run both views ``[B, 1, S, S]`` in [0, 1] and the scalar inputs."""
        ctx = torch.no_grad() if self.freeze else torch.enable_grad()
        with ctx:
            f = self.front(self._prep(front))
            s = self.side(self._prep(side))
        return self.head(torch.cat([f, s, scalars], dim=1))


def augment(x: torch.Tensor) -> torch.Tensor:
    """Random affine jitter plus erosion/dilation on a batch ``[B, 1, S, S]``."""
    b = x.shape[0]
    angle = (torch.rand(b, device=x.device) - 0.5) * 2 * np.deg2rad(5)
    scale = 1 + (torch.rand(b, device=x.device) - 0.5) * 0.16
    shift = (torch.rand(b, 2, device=x.device) - 0.5) * 0.08
    cos, sin = torch.cos(angle) / scale, torch.sin(angle) / scale
    theta = torch.stack(
        [torch.stack([cos, -sin, shift[:, 0]], 1), torch.stack([sin, cos, shift[:, 1]], 1)], 1
    )
    grid = F.affine_grid(theta, x.shape, align_corners=False)
    x = F.grid_sample(x, grid, align_corners=False)
    # Mimic background-removal defects: dilate or erode some masks by ~1 px.
    kind = torch.rand(b, device=x.device)
    dil = F.max_pool2d(x, 3, 1, 1)
    ero = 1 - F.max_pool2d(1 - x, 3, 1, 1)
    x = torch.where((kind < 0.15).view(-1, 1, 1, 1), dil, x)
    x = torch.where(((kind >= 0.15) & (kind < 0.3)).view(-1, 1, 1, 1), ero, x)
    return x


# ---------------------------------------------------------------- training
def scalars_of(d: dict, hw_mu: np.ndarray, hw_sd: np.ndarray, gender: bool) -> torch.Tensor:
    """Standardized height and weight (plus gender) as the head's scalar input."""
    cols = [(d["hw"] - hw_mu) / hw_sd]
    if gender:
        cols.append(d["male"].astype(np.float32)[:, None])
    return torch.tensor(np.concatenate(cols, axis=1), dtype=torch.float32)


def run(args: argparse.Namespace) -> dict:
    """Train one configuration and return its metrics."""
    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    data = Path(args.data)
    lim = 192 if args.smoke else None
    train_all = load_split(data, "train", lim)
    tests = {s: load_split(data, s, 64 if args.smoke else None) for s in ("testA", "testB")}

    people = np.unique(train_all["subject"])
    val_people = set(rng.choice(people, size=max(2, len(people) // 10), replace=False))
    is_val = np.array([s in val_people for s in train_all["subject"]])
    tr, va = subset(train_all, ~is_val), subset(train_all, is_val)

    coef, *_ = np.linalg.lstsq(lin_design(tr, args.gender), tr["y"], rcond=None)
    resid = tr["y"] - lin_design(tr, args.gender) @ coef
    r_mu, r_sd = resid.mean(0), resid.std(0) + 1e-6
    hw_mu, hw_sd = tr["hw"].mean(0), tr["hw"].std(0)
    n_scalars = 2 + int(args.gender)

    def to_t(d: dict) -> torch.Tensor:
        return torch.from_numpy(d["imgs"])  # uint8 [N, 2, S, S]

    x_tr, x_va = to_t(tr), to_t(va)
    s_tr, s_va = scalars_of(tr, hw_mu, hw_sd, args.gender), scalars_of(
        va, hw_mu, hw_sd, args.gender
    )
    y_tr = torch.tensor((resid - r_mu) / r_sd, dtype=torch.float32)

    model = Net(n_scalars, pretrained=not args.no_pretrained, freeze=args.freeze).to(device)
    groups = [{"params": model.head.parameters(), "lr": args.lr_head}]
    if not args.freeze:
        groups.append(
            {
                "params": [*model.front.parameters(), *model.side.parameters()],
                "lr": args.lr_backbone,
            }
        )
    opt = torch.optim.AdamW(groups, weight_decay=args.wd)
    steps = args.epochs * int(np.ceil(len(x_tr) / args.bs))
    sched = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=[g["lr"] for g in groups], total_steps=steps, pct_start=0.1
    )
    loss_fn = {"l1": nn.L1Loss(), "huber": nn.SmoothL1Loss(beta=0.5), "mse": nn.MSELoss()}[
        args.loss
    ]
    use_amp = device.type == "cuda"
    scaler = torch.amp.GradScaler(enabled=use_amp)

    def views(xb: torch.Tensor, aug: bool) -> tuple[torch.Tensor, torch.Tensor]:
        xb = xb.to(device).float().div_(255)
        front, side = xb[:, :1], xb[:, 1:]
        return (augment(front), augment(side)) if aug else (front, side)

    @torch.no_grad()
    def predict(d: dict, x: torch.Tensor, s: torch.Tensor) -> np.ndarray:
        model.eval()
        out = []
        for i in range(0, len(x), 128):
            f, sd = views(x[i : i + 128], False)
            with torch.autocast(device.type, enabled=use_amp):
                out.append(model(f, sd, s[i : i + 128].to(device)).float().cpu().numpy())
        return lin_design(d, args.gender) @ coef + np.concatenate(out) * r_sd + r_mu

    best, best_state, best_epoch, history = float("inf"), None, 0, []
    t0 = time.time()
    for epoch in range(args.epochs):
        model.train()
        perm = torch.randperm(len(x_tr))
        total = 0.0
        for i in range(0, len(perm), args.bs):
            idx = perm[i : i + args.bs]
            if len(idx) < 2:
                continue
            f, sd = views(x_tr[idx], args.aug)
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device.type, enabled=use_amp):
                pred = model(f, sd, s_tr[idx].to(device))
            loss = loss_fn(pred.float(), y_tr[idx].to(device))
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            sched.step()
            total += float(loss) * len(idx)
        val_mae = float(np.abs(predict(va, x_va, s_va) - va["y"]).mean())
        history.append({"epoch": epoch, "train_loss": total / len(x_tr), "val_mae": val_mae})
        print(
            f"[{args.name}] epoch {epoch + 1:3d}/{args.epochs} "
            f"loss={total / len(x_tr):.4f} val={val_mae:.3f} ({time.time() - t0:.0f}s)",
            flush=True,
        )
        if val_mae < best:
            best, best_epoch = val_mae, epoch
            # deepcopy keeps the ``_metadata`` (version) MNASNet needs to reload.
            best_state = copy.deepcopy(model.state_dict())

    model.load_state_dict(best_state)
    result = {
        "name": args.name,
        "args": {k: str(v) for k, v in vars(args).items()},
        "best_epoch": best_epoch,
        "val_mae": best,
        "history": history,
    }
    for split, d in tests.items():
        s = scalars_of(d, hw_mu, hw_sd, args.gender)
        result[split] = mae_table(d["y"], predict(d, to_t(d), s))
    print(
        f"[{args.name}] best epoch {best_epoch + 1}: val={best:.3f} "
        f"A={result['testA']['mean']:.3f} B={result['testB']['mean']:.3f}",
        flush=True,
    )

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.name}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    if not args.smoke:
        torch.save(
            {
                "state_dict": best_state,
                "linear_coef": coef,
                "resid_mean": r_mu,
                "resid_std": r_sd,
                "hw_mean": hw_mu,
                "hw_std": hw_sd,
                "gender": args.gender,
            },
            out / f"{args.name}.pt",
        )
    return result


def main() -> None:
    """Parse arguments and run one configuration."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--name", default="run")
    p.add_argument("--data", default="data")
    p.add_argument("--out", default="runs")
    p.add_argument("--epochs", type=int, default=25)
    p.add_argument("--bs", type=int, default=32)
    p.add_argument("--lr-head", type=float, default=1e-3)
    p.add_argument("--lr-backbone", type=float, default=1e-4)
    p.add_argument("--wd", type=float, default=1e-2)
    p.add_argument("--loss", choices=["l1", "huber", "mse"], default="l1")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--freeze", action="store_true", help="keep the backbones frozen")
    p.add_argument("--aug", action="store_true", help="GPU augmentation")
    p.add_argument("--gender", action="store_true", help="use gender (linear model and head)")
    p.add_argument("--no-pretrained", action="store_true", help="skip ImageNet weights")
    p.add_argument("--smoke", action="store_true", help="tiny run to check the code")
    args = p.parse_args()
    if args.smoke:
        args.epochs, args.bs = 1, 16
    run(args)


if __name__ == "__main__":
    main()
