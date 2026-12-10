"""Baseline 1: linear regression from height and weight only (no images).

Fits on the BodyM train split and reports the mean absolute error (cm) per
measurement on Test Set A and Test Set B. If an image model cannot beat this
by a clear margin, the images are not adding information.

Usage
-----
    python ml/baseline_hw.py [--data ml/data] [--out ml/runs/baseline_hw.json]
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

MEASURES = [
    "ankle",
    "arm-length",
    "bicep",
    "calf",
    "chest",
    "forearm",
    "height",
    "hip",
    "leg-length",
    "shoulder-breadth",
    "shoulder-to-crotch",
    "thigh",
    "waist",
    "wrist",
]


def _read(path: Path) -> dict[str, dict[str, str]]:
    """Read a CSV into ``{subject_id: row}``."""
    with path.open(newline="", encoding="utf-8") as f:
        return {row["subject_id"]: row for row in csv.DictReader(f)}


def load_split(data_dir: Path, split: str) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(inputs, targets)`` for one split, aligned on ``subject_id``.

    Inputs have columns ``height_cm, weight_kg, is_male``; targets follow
    ``MEASURES``.
    """
    meta = _read(data_dir / split / "hwg_metadata.csv")
    meas = _read(data_dir / split / "measurements.csv")
    ids = sorted(set(meta) & set(meas))
    x = np.array(
        [
            [float(meta[i]["height_cm"]), float(meta[i]["weight_kg"]), meta[i]["gender"] == "male"]
            for i in ids
        ],
        dtype=float,
    )
    y = np.array([[float(meas[i][m]) for m in MEASURES] for i in ids])
    return x, y


def design(x: np.ndarray, use_gender: bool) -> np.ndarray:
    """Build the design matrix: intercept, height, weight (and gender)."""
    cols = [np.ones(len(x)), x[:, 0], x[:, 1]]
    if use_gender:
        cols.append(x[:, 2])
    return np.column_stack(cols)


def mae_table(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Return the per-measure MAE plus the overall mean."""
    err = np.abs(y_true - y_pred).mean(axis=0)
    out = {m: float(e) for m, e in zip(MEASURES, err)}
    out["mean"] = float(err.mean())
    return out


def main() -> None:
    """Fit the baselines on train and print MAE tables for Test A and B."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="ml/data", type=Path)
    parser.add_argument("--out", default="ml/runs/baseline_hw.json", type=Path)
    args = parser.parse_args()

    x_train, y_train = load_split(args.data, "train")
    tests = {s: load_split(args.data, s) for s in ("testA", "testB")}

    results: dict[str, dict] = {}
    # "mean": predict the train mean; "hw": height+weight; "hwg": + gender.
    for name, use_gender in (("hw", False), ("hwg", True)):
        coef, *_ = np.linalg.lstsq(design(x_train, use_gender), y_train, rcond=None)
        for split, (x, y) in tests.items():
            results.setdefault(split, {})[name] = mae_table(y, design(x, use_gender) @ coef)
    for split, (x, y) in tests.items():
        pred = np.tile(y_train.mean(axis=0), (len(y), 1))
        results[split]["mean"] = mae_table(y, pred)

    results["n"] = {"train": len(y_train), **{s: len(v[1]) for s, v in tests.items()}}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2), encoding="utf-8")

    for split in tests:
        print(f"\n{split} (n={len(tests[split][1])}) — MAE in cm")
        print(f"{'measure':20s}{'mean':>8s}{'h+w':>8s}{'h+w+g':>8s}")
        for m in MEASURES + ["mean"]:
            r = results[split]
            print(f"{m:20s}{r['mean'][m]:8.2f}{r['hw'][m]:8.2f}{r['hwg'][m]:8.2f}")


if __name__ == "__main__":
    main()
