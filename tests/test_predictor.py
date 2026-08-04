from pathlib import Path

import pytest

from predictor import Forecaster, load_rows


MODEL = Forecaster.load(Path(__file__).parents[1] / "model" / "public-facebook-v1.json")


def test_forecast_is_a_range_and_discloses_fallback():
    result = MODEL.forecast({"followers": 50000, "format": "Video", "category": 2, "month": 8, "weekday": 3, "hour": 14, "paid": 0}, "US", "FL")
    for metric in ("reach", "interactions"):
        assert result["forecast"][metric]["low"] <= result["forecast"][metric]["expected"] <= result["forecast"][metric]["high"]
    assert result["confidence"] == "low"
    assert result["fallback_depth"] == 3
    assert "not a promise" in result["warning"]


def test_owned_training_csv_rejects_personal_fields(tmp_path):
    path = tmp_path / "owned.csv"
    path.write_text("followers,format,category,month,weekday,hour,paid,reach,interactions,patient_email\n", encoding="utf-8")
    with pytest.raises(ValueError, match="patient_email"):
        load_rows(path)
