from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import app
from predictor import Forecaster, load_rows


MODEL = Forecaster.load(Path(__file__).parents[1] / "model" / "public-facebook-v1.json")
client = TestClient(app)


def test_forecast_is_a_range_and_discloses_fallback():
    result = MODEL.forecast({"followers": 50000, "format": "Video", "category": 2, "month": 8, "weekday": 3, "hour": 14, "paid": 0}, "US", "FL")
    for metric in ("reach", "interactions"):
        assert result["forecast"][metric]["low"] <= result["forecast"][metric]["expected"] <= result["forecast"][metric]["high"]
    assert result["confidence"] == "low"
    assert result["fallback_depth"] == 3
    assert "not a promise" in result["warning"]


def test_http_response_has_trace_header():
    response = client.get("/api/v1/health")
    assert response.headers["X-Trace-ID"]


def test_owned_training_csv_rejects_personal_fields(tmp_path):
    path = tmp_path / "owned.csv"
    path.write_text("followers,format,category,month,weekday,hour,paid,reach,interactions,patient_email\n", encoding="utf-8")
    with pytest.raises(ValueError, match="patient_email"):
        load_rows(path)


def test_editable_inputs_change_the_forecast_and_explain_their_effect():
    base = {"followers": 50000, "format": "Video", "category": 2, "month": 8, "weekday": 3, "hour": 14, "paid": 0}
    video = MODEL.forecast(base, "US", None)
    photo = MODEL.forecast({**base, "format": "Photo"}, "US", None)
    larger_audience = MODEL.forecast({**base, "followers": 100000}, "US", None)

    assert video["forecast"] != photo["forecast"]
    assert video["forecast"] != larger_audience["forecast"]
    assert {item["field"] for item in video["input_sensitivity"]} == {"format", "paid", "hour", "weekday", "month", "category", "followers"}
