import numpy as np
import pytest

from app.services.ridge_model import MEASURES, RidgeResidualModel, variant_for


def _expected(arrays, variant, features, row):
    base = np.array(row) @ arrays[f"{variant}_lin"]
    z = (features - arrays["img_mean"]) / arrays["img_std"]
    return (
        base + (z @ arrays[f"{variant}_w"]) * arrays[f"{variant}_r_sd"] + arrays[f"{variant}_r_mu"]
    )


def test_variant_selection():
    assert variant_for("male") == "g"
    assert variant_for(" Female ") == "g"
    assert variant_for("other") == "hw"
    assert variant_for("") == "hw"
    assert variant_for(None) == "hw"


def test_predict_matches_the_formula_for_each_variant(ridge_artifact):
    path, arrays = ridge_artifact
    model = RidgeResidualModel.from_npz(path)
    features = np.random.default_rng(1).normal(size=2560)

    out = model.predict(features, 175.0, 70.0, "male")
    expected = _expected(arrays, "g", features, [1, 175.0, 70.0, 1.0])
    assert list(out) == MEASURES
    assert np.allclose([out[m] for m in MEASURES], expected)

    out = model.predict(features, 175.0, 70.0, "female")
    expected = _expected(arrays, "g", features, [1, 175.0, 70.0, 0.0])
    assert np.allclose([out[m] for m in MEASURES], expected)

    out = model.predict(features, 175.0, 70.0, "other")
    expected = _expected(arrays, "hw", features, [1, 175.0, 70.0])
    assert np.allclose([out[m] for m in MEASURES], expected)


def test_metadata_and_name(ridge_artifact):
    path, _ = ridge_artifact
    assert RidgeResidualModel.from_npz(path).name == "ridge-test"


def test_wrong_feature_size_is_rejected(ridge_artifact):
    path, _ = ridge_artifact
    with pytest.raises(ValueError):
        RidgeResidualModel.from_npz(path).predict(np.zeros(10), 170, 70, "male")
