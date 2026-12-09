from app.services.prediction_service import PredictionService


def test_values_are_clamped_and_rounded():
    result = PredictionService()._post_process_predictions({"wrist": -5.0, "ankle": 80.123})
    assert result["wrist"] == 0.1
    assert result["ankle"] == 80.1


def test_chest_waist_and_height_are_no_longer_rewritten():
    # The old swap and height override hid model errors (docs/10, item 13).
    result = PredictionService()._post_process_predictions(
        {"chest": 80.0, "waist": 90.0, "height": 120.0}
    )
    assert (result["chest"], result["waist"], result["height"]) == (80.0, 90.0, 120.0)
