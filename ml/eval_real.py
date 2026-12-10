"""Evaluate the production pipeline on real photos with tape measurements.

Runs the same code as the API (``ImageService`` + ``PredictionService``) on
photos you collected following ``docs/15-protocolo-validacao-fotos-reais.md``
and compares the 14 predictions with tape measurements. It reports, per
measurement: the mean absolute error (MAE), the bias (systematic offset), the
spread, the share of captures within 2 and 3 cm, and the reliability of the
tape itself (from repeated measurements). It also answers whether the photos
help at all by comparing with the linear height/weight/gender model alone.

Data layout (default ``ml/data/real``, ignored by git, never commit photos)::

    participants.csv   participant_id, gender, height_cm, weight_kg, age,
                       <measure>_1, <measure>_2 (second tape reading optional)
    captures.csv       capture_id, participant_id, clothing, front, side, notes
    photos/            the image files named in captures.csv
    masks/             created here: silhouettes (no faces) per capture

Usage
-----
    python ml/eval_real.py --init                # create the empty skeleton
    python ml/eval_real.py                       # evaluate (needs rembg model)
    python ml/eval_real.py --flip-side           # try the mirrored side view

Once ``masks/`` is filled you may delete ``photos/`` yourself and re-run: masks
are reused, so no face has to be kept. The script never deletes anything.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np
from baseline_hw import MEASURES

ROOT = Path(__file__).resolve().parent.parent
COLS = [m.replace("-", "_") for m in MEASURES]
PARTICIPANT_FIELDS = ["participant_id", "gender", "height_cm", "weight_kg", "age"] + [
    f"{c}_{r}" for c in COLS for r in (1, 2)
]
CAPTURE_FIELDS = ["capture_id", "participant_id", "clothing", "front", "side", "notes"]
HEIGHT = MEASURES.index("height")


# ------------------------------------------------------------ data
def init_skeleton(data_dir: Path) -> None:
    """Create empty CSV templates and the photo folder."""
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "photos").mkdir(exist_ok=True)
    for name, fields in (
        ("participants.csv", PARTICIPANT_FIELDS),
        ("captures.csv", CAPTURE_FIELDS),
    ):
        path = data_dir / name
        if path.exists():
            print(f"kept existing {path}")
            continue
        with path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(fields)
        print(f"created {path}")


def finite_or_none(obj):
    """Recursively replace non-finite floats by ``None`` (valid JSON)."""
    if isinstance(obj, dict):
        return {k: finite_or_none(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [finite_or_none(v) for v in obj]
    if isinstance(obj, (float, np.floating)):
        return float(obj) if np.isfinite(obj) else None
    return obj


def read_csv(path: Path) -> list[dict]:
    """Read a CSV into a list of dicts, ignoring fully empty rows.

    The separator is detected from the header, so files saved by Excel in
    Portuguese (``;`` separator, decimal comma) work as well as ``,`` files.
    """
    text = path.read_text(encoding="utf-8-sig")
    header = text.splitlines()[0] if text else ""
    delimiter = ";" if header.count(";") > header.count(",") else ","
    rows = csv.DictReader(text.splitlines(), delimiter=delimiter)
    return [r for r in rows if any((v or "").strip() for v in r.values())]


def _num(value: str | None) -> float:
    try:
        return float((value or "").strip().replace(",", "."))
    except ValueError:
        return float("nan")


def tape_values(row: dict) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(mean_of_readings, tem_pairs)`` for one participant.

    ``mean_of_readings`` has 14 values (NaN when no reading). ``tem_pairs``
    holds ``reading_1 - reading_2`` where both exist, else NaN.
    """
    r1 = np.array([_num(row.get(f"{c}_1")) for c in COLS])
    r2 = np.array([_num(row.get(f"{c}_2")) for c in COLS])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # all-NaN column -> NaN
        mean = np.nanmean(np.vstack([r1, r2]), axis=0)
    return mean, r1 - r2


def validate(participants: list[dict], captures: list[dict], data_dir: Path, need_photos: dict):
    """Return a list of human-readable problems in the collected data."""
    problems, ids = [], set()
    for p in participants:
        pid = p["participant_id"].strip()
        if pid in ids:
            problems.append(f"participants.csv: duplicate participant_id {pid}")
        ids.add(pid)
        if p["gender"].strip().lower() not in ("male", "female", "other"):
            problems.append(f"{pid}: gender must be male, female or other")
        if not (100 <= _num(p["height_cm"]) <= 250):
            problems.append(f"{pid}: height_cm missing or outside 100-250")
        if not (25 <= _num(p["weight_kg"]) <= 400):
            problems.append(f"{pid}: weight_kg missing or outside 25-400")
    for c in captures:
        cid = c["capture_id"].strip()
        if c["participant_id"].strip() not in ids:
            problems.append(f"{cid}: unknown participant_id {c['participant_id']}")
        for view in ("front", "side"):
            if need_photos[cid][view] and not (data_dir / "photos" / c[view].strip()).exists():
                problems.append(f"{cid}: photo not found: photos/{c[view]}")
    return problems


# ------------------------------------------------------------ metrics
def summarize(pred: np.ndarray, base: np.ndarray, tape: np.ndarray) -> dict:
    """Per-measure error statistics for two models against the tape.

    Parameters
    ----------
    pred, base : np.ndarray
        ``(n_captures, 14)`` predictions of the full model and of the linear
        model alone.
    tape : np.ndarray
        ``(n_captures, 14)`` tape values, NaN where missing.
    """
    out: dict = {}
    for name, p in (("full", pred), ("linear", base)):
        err = p - tape
        stats = {}
        for i, m in enumerate(MEASURES):
            e = err[:, i][np.isfinite(err[:, i])]
            if len(e) == 0:
                continue
            stats[m] = {
                "n": int(len(e)),
                "mae": float(np.abs(e).mean()),
                "bias": float(e.mean()),
                "sd": float(e.std(ddof=1)) if len(e) > 1 else float("nan"),
                "within_2": float((np.abs(e) <= 2).mean()),
                "within_3": float((np.abs(e) <= 3).mean()),
            }
        out[name] = stats
    return out


def per_person_error(pred: np.ndarray, tape: np.ndarray, people: np.ndarray) -> dict[str, float]:
    """Mean absolute error per participant, excluding height, over all captures."""
    err = np.abs(pred - tape)
    err[:, HEIGHT] = np.nan
    result = {}
    for pid in np.unique(people):
        e = err[people == pid]
        if np.isfinite(e).any():
            result[pid] = float(np.nanmean(e))
    return result


def bootstrap_ci(values: np.ndarray, n_boot: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% percentile interval of the mean, resampling participants."""
    rng = np.random.default_rng(seed)
    means = rng.choice(values, size=(n_boot, len(values)), replace=True).mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def tem(pairs: np.ndarray) -> np.ndarray:
    """Technical error of measurement per column from reading differences."""
    out = np.full(pairs.shape[1], np.nan)
    for j in range(pairs.shape[1]):
        d = pairs[:, j][np.isfinite(pairs[:, j])]
        if len(d) >= 2:
            out[j] = float(np.sqrt((d**2).sum() / (2 * len(d))))
    return out


# ------------------------------------------------------------ run
def run(args: argparse.Namespace) -> None:
    """Evaluate the collected data and print/write the report."""
    data_dir = Path(args.data)
    participants = read_csv(data_dir / "participants.csv")
    captures = read_csv(data_dir / "captures.csv")
    if not participants or not captures:
        sys.exit(
            "participants.csv and captures.csv need at least one row (see --init and the protocol)."
        )

    masks_dir = data_dir / "masks"
    masks_dir.mkdir(exist_ok=True)

    def mask_path(cid: str, view: str) -> Path:
        return masks_dir / f"{cid.strip()}_{view}.png"

    need = {
        c["capture_id"].strip(): {
            v: args.redo_masks or not mask_path(c["capture_id"], v).exists()
            for v in ("front", "side")
        }
        for c in captures
    }
    problems = validate(participants, captures, data_dir, need)
    if problems:
        print("Fix these problems in the data first:")
        for p in problems:
            print(" -", p)
        sys.exit(1)

    # The app reads its settings at import time and creates folders in the
    # working directory, so point it at the model files and a scratch folder.
    os.environ.setdefault("DATABASE_URL", "sqlite://")
    os.environ.setdefault("SECRET_KEY", "eval-only")
    os.environ["FEATURES_MODEL_PATH"] = str(Path(args.features).resolve())
    os.environ["RIDGE_MODEL_PATH"] = str(Path(args.ridge).resolve())
    os.chdir(tempfile.mkdtemp(prefix="eval_real_"))
    sys.path.insert(0, str(ROOT / "Backend"))
    from app.services.image_service import MIN_MASK_CONFIDENCE, ImageService  # noqa: PLC0415
    from app.services.prediction_service import PredictionService  # noqa: PLC0415
    from app.services.ridge_model import lin_row, variant_for  # noqa: PLC0415
    from app.services.silhouette import crop_to_square, to_input  # noqa: PLC0415
    from PIL import Image  # noqa: PLC0415

    images = ImageService()
    service = PredictionService()
    asyncio.run(service.initialize())
    pmap = {p["participant_id"].strip(): p for p in participants}

    min_conf = MIN_MASK_CONFIDENCE if args.min_confidence is None else args.min_confidence
    conf_path = masks_dir / "confidence.json"
    confidence = json.loads(conf_path.read_text()) if conf_path.exists() else {}

    rows, rejected, status = [], [], []
    for c in captures:
        cid, pid = c["capture_id"].strip(), c["participant_id"].strip()
        tensors = {}
        for view in ("front", "side"):
            mp = mask_path(cid, view)
            if need[cid][view]:
                mask, conf = images.segment((data_dir / "photos" / c[view].strip()).read_bytes())
                Image.fromarray(mask).save(mp)
                confidence[f"{cid}_{view}"] = conf
                conf_path.write_text(json.dumps(confidence, indent=1))
            mask = np.asarray(Image.open(mp).convert("L"))
            if view == "side" and args.flip_side:
                mask = np.fliplr(mask)
            tensors[view] = to_input(crop_to_square(mask))
        confs = {v: confidence.get(f"{cid}_{v}") for v in ("front", "side")}
        low = [v for v, x in confs.items() if x is not None and x < min_conf]
        status.append(
            [
                cid,
                pid,
                c["clothing"].strip(),
                confs["front"],
                confs["side"],
                "rejected" if low else "ok",
            ]
        )
        if low:
            rejected.append((cid, f"mask confidence below {min_conf:g} in: {', '.join(low)}"))
            continue
        p = pmap[pid]
        h, w, g = _num(p["height_cm"]), _num(p["weight_kg"]), p["gender"].strip().lower()
        full = asyncio.run(service.predict(tensors["front"], tensors["side"], h, w, gender=g))
        v = variant_for(g)
        base = lin_row(h, w, g, v) @ service.ridge.arrays[f"{v}_lin"]
        tape, _ = tape_values(p)
        rows.append(
            {
                "capture_id": cid,
                "participant_id": pid,
                "gender": g,
                "clothing": c["clothing"].strip().lower() or "unknown",
                "pred": np.array([full[m] for m in MEASURES]),
                "base": base,
                "tape": tape,
            }
        )

    print(f"\ncaptures evaluated: {len(rows)} | rejected by the person check: {len(rejected)}")
    for cid, why in rejected:
        print(f"  rejected {cid}: {why}")
    known = [x for s in status for x in s[3:5] if x is not None]
    if known:
        print(
            f"mask confidence (threshold {min_conf:g}): min {min(known):.2f}, "
            f"median {float(np.median(known)):.2f}, max {max(known):.2f}"
        )
    if not rows:
        sys.exit("nothing to evaluate")

    pred = np.array([r["pred"] for r in rows])
    base = np.array([r["base"] for r in rows])
    tape = np.array([r["tape"] for r in rows])
    people = np.array([r["participant_id"] for r in rows])
    stats = summarize(pred, base, tape)

    pairs = np.array([tape_values(p)[1] for p in participants])
    tem_cm = tem(pairs)
    meta_b = service.ridge.meta.get("test_mae_cm", {})
    n_people = len(np.unique(people))

    print(f"participants with captures: {n_people}")
    print(
        f"\n{'measure':20s}{'n':>4s}{'MAE':>7s}{'bias':>7s}{'sd':>6s}{'<2cm':>6s}{'<3cm':>6s}"
        f"{'lin MAE':>9s}{'tape TEM':>9s}{'BodyM B':>9s}"
    )
    for i, m in enumerate(MEASURES):
        s, b = stats["full"].get(m), stats["linear"].get(m)
        if not s:
            continue
        ref = meta_b.get("g", {}).get("testB", {}).get(m, float("nan"))
        print(
            f"{m:20s}{s['n']:4d}{s['mae']:7.2f}{s['bias']:+7.2f}{s['sd']:6.2f}"
            f"{s['within_2'] * 100:5.0f}%{s['within_3'] * 100:5.0f}%"
            f"{b['mae']:9.2f}{tem_cm[i]:9.2f}{ref:9.2f}"
        )

    # Overall numbers per participant (people, not captures, are the sample).
    full_pp = per_person_error(pred, tape, people)
    lin_pp = per_person_error(base, tape, people)
    ids = sorted(set(full_pp) & set(lin_pp))
    f_arr = np.array([full_pp[i] for i in ids])
    l_arr = np.array([lin_pp[i] for i in ids])
    summary = {"n_people": len(ids), "n_captures": len(rows), "n_rejected": len(rejected)}
    if len(ids) >= 2:
        f_lo, f_hi = bootstrap_ci(f_arr)
        d_lo, d_hi = bootstrap_ci(f_arr - l_arr)
        summary |= {
            "mae_excl_height": float(f_arr.mean()),
            "mae_excl_height_ci95": [f_lo, f_hi],
            "linear_only_mae_excl_height": float(l_arr.mean()),
            "delta_vs_linear": float((f_arr - l_arr).mean()),
            "delta_ci95": [d_lo, d_hi],
        }
        print(
            f"\nOVERALL (excluding height, {len(ids)} people): MAE {f_arr.mean():.2f} cm "
            f"[95% CI {f_lo:.2f}, {f_hi:.2f}]"
        )
        print(
            f"linear model alone: {l_arr.mean():.2f} cm | photos change the error by "
            f"{(f_arr - l_arr).mean():+.2f} cm [95% CI {d_lo:+.2f}, {d_hi:+.2f}] "
            "(negative = photos help)"
        )
    else:
        print("\nNeed at least 2 participants for overall numbers and confidence intervals.")

    for key in ("clothing", "gender"):
        print(f"\nMAE excluding height by {key}:")
        for val in sorted({r[key] for r in rows}):
            sel = np.array([r[key] == val for r in rows])
            e = np.abs(pred[sel] - tape[sel])
            e[:, HEIGHT] = np.nan
            print(f"  {val:10s} captures={int(sel.sum()):3d} MAE={np.nanmean(e):.2f} cm")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "real_eval_predictions.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["capture_id", "participant_id", "clothing", "measure", "tape", "pred", "linear"]
        )
        for r in rows:
            for i, m in enumerate(MEASURES):
                w.writerow(
                    [
                        r["capture_id"],
                        r["participant_id"],
                        r["clothing"],
                        m,
                        r["tape"][i],
                        round(float(r["pred"][i]), 2),
                        round(float(r["base"][i]), 2),
                    ]
                )
    with (out / "real_eval_captures.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["capture_id", "participant_id", "clothing", "conf_front", "conf_side", "status"]
        )
        w.writerows(status)
    (out / "real_eval_summary.json").write_text(
        json.dumps(
            finite_or_none(
                {
                    "summary": summary,
                    "per_measure": stats,
                    "tape_tem_cm": dict(zip(MEASURES, tem_cm.tolist())),
                }
            ),
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nwrote {out / 'real_eval_predictions.csv'} and real_eval_summary.json")


def main() -> None:
    """Parse arguments and either create the skeleton or evaluate."""
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--data", default=ROOT / "ml" / "data" / "real", type=Path)
    p.add_argument("--out", default=ROOT / "ml" / "runs", type=Path)
    p.add_argument("--features", default=ROOT / "Backend" / "models" / "backbones.onnx", type=Path)
    p.add_argument("--ridge", default=ROOT / "Backend" / "models" / "ridge_v1.npz", type=Path)
    p.add_argument("--init", action="store_true", help="create the empty CSV skeleton and exit")
    p.add_argument("--flip-side", action="store_true", help="mirror the side silhouette")
    p.add_argument(
        "--min-confidence",
        type=float,
        default=None,
        help="reject captures whose mask confidence is below this (default: the API value)",
    )
    p.add_argument("--redo-masks", action="store_true", help="segment again even if masks exist")
    args = p.parse_args()
    if args.init:
        init_skeleton(args.data)
        return
    run(args)


if __name__ == "__main__":
    main()
