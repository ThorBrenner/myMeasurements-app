from app.services.prediction_service import PredictionService


def _service() -> PredictionService:
    return PredictionService()


def test_values_are_clamped_and_rounded():
    result = _service()._post_process_predictions({"wrist": -5.0, "ankle": 80.123}, 170, 70)
    assert result["wrist"] == 0.1
    assert result["ankle"] == 80.1


def test_height_far_from_input_is_replaced_by_input():
    result = _service()._post_process_predictions({"height": 120.0}, 175, 70)
    assert result["height"] == 175


def test_height_close_to_input_is_kept():
    result = _service()._post_process_predictions({"height": 172.0}, 175, 70)
    assert result["height"] == 172.0


def test_chest_and_waist_are_swapped_when_waist_is_larger():
    # NOTE: this documents current behaviour, which hides model errors
    # (docs/10-divida-tecnica.md, item 13). Update the test when it changes.
    result = _service()._post_process_predictions({"chest": 80.0, "waist": 90.0}, 170, 70)
    assert result["chest"] == 90.0
    assert result["waist"] == 80.0
