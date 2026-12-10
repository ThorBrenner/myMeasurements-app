import sys
from pathlib import Path

import numpy as np
import pytest

ML = Path(__file__).resolve().parents[2] / "ml"
pytestmark = pytest.mark.skipif(not ML.exists(), reason="ml/ is not part of this checkout")

if ML.exists():
    sys.path.insert(0, str(ML))
    import eval_real as ev


def test_read_csv_accepts_comma_and_semicolon_files(tmp_path):
    comma = tmp_path / "a.csv"
    comma.write_text("participant_id,height_cm\nP01,170.5\n,\n", encoding="utf-8")
    semi = tmp_path / "b.csv"
    semi.write_text("participant_id;height_cm\nP01;170,5\n", encoding="utf-8-sig")
    assert ev.read_csv(comma) == [{"participant_id": "P01", "height_cm": "170.5"}]
    rows = ev.read_csv(semi)
    assert rows == [{"participant_id": "P01", "height_cm": "170,5"}]
    assert ev._num(rows[0]["height_cm"]) == 170.5


def test_tape_values_average_two_readings_and_keep_missing_as_nan():
    row = {"chest_1": "100", "chest_2": "102", "waist_1": "80,0", "hip_1": "", "hip_2": ""}
    mean, diff = ev.tape_values(row)
    names = ev.COLS
    assert mean[names.index("chest")] == 101
    assert mean[names.index("waist")] == 80  # single reading is used as is
    assert np.isnan(mean[names.index("hip")])
    assert diff[names.index("chest")] == -2
    assert np.isnan(diff[names.index("waist")])


def test_tem_from_reading_differences():
    pairs = np.full((4, 14), np.nan)
    pairs[:, 0] = [1.0, -1.0, 1.0, -1.0]  # |d| = 1 -> TEM = sqrt(4 / 8)
    out = ev.tem(pairs)
    assert out[0] == pytest.approx(np.sqrt(0.5))
    assert np.isnan(out[1])


def test_summarize_reports_bias_mae_and_ignores_missing_tape():
    tape = np.full((4, 14), 100.0)
    tape[3, 0] = np.nan
    pred = tape + 2.0  # always 2 cm too high
    pred[:, 1] = tape[:, 1] - np.array([1.0, 1.0, 3.0, 3.0])
    base = tape + 5.0
    s = ev.summarize(pred, base, tape)
    ankle, arm = s["full"]["ankle"], s["full"]["arm-length"]
    assert ankle["n"] == 3 and ankle["bias"] == pytest.approx(2.0) and ankle["mae"] == 2.0
    assert arm["bias"] == pytest.approx(-2.0) and arm["within_2"] == 0.5
    assert s["linear"]["ankle"]["mae"] == 5.0


def test_per_person_error_averages_captures_and_skips_height():
    tape = np.full((3, 14), 50.0)
    pred = tape + 1.0
    pred[:, ev.HEIGHT] = tape[:, ev.HEIGHT] + 100.0  # must not count
    pred[2] += 2.0  # P02 has a worse second capture
    out = ev.per_person_error(pred, tape, np.array(["P01", "P02", "P02"]))
    assert out["P01"] == pytest.approx(1.0)
    assert out["P02"] == pytest.approx(2.0)


def test_bootstrap_ci_brackets_the_mean_and_is_reproducible():
    values = np.array([1.0, 1.5, 2.0, 2.5, 3.0, 1.2, 1.8, 2.2])
    lo, hi = ev.bootstrap_ci(values)
    assert lo < values.mean() < hi
    assert (lo, hi) == ev.bootstrap_ci(values)


def test_validate_reports_data_problems(tmp_path):
    participants = [
        {"participant_id": "P01", "gender": "male", "height_cm": "170", "weight_kg": "70"},
        {"participant_id": "P01", "gender": "x", "height_cm": "20", "weight_kg": ""},
    ]
    captures = [{"capture_id": "C1", "participant_id": "P09", "front": "f.jpg", "side": "s.jpg"}]
    need = {"C1": {"front": True, "side": False}}
    problems = "\n".join(ev.validate(participants, captures, tmp_path, need))
    for expected in (
        "duplicate",
        "gender",
        "height_cm",
        "weight_kg",
        "unknown participant",
        "f.jpg",
    ):
        assert expected in problems
    assert "s.jpg" not in problems  # a cached mask makes the photo optional


def test_finite_or_none_makes_valid_json():
    assert ev.finite_or_none({"a": [float("nan"), 1.0], "b": np.float64("inf")}) == {
        "a": [None, 1.0],
        "b": None,
    }
