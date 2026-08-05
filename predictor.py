from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

FORMATS = ("Photo", "Status", "Video", "Link")


def _features(row: dict[str, Any]) -> list[float]:
    month, weekday, hour = int(row["month"]), int(row["weekday"]), int(row["hour"])
    values = [
        1.0,
        math.log1p(float(row["followers"])),
        float(row["category"]),
        math.sin(2 * math.pi * month / 12),
        math.cos(2 * math.pi * month / 12),
        math.sin(2 * math.pi * weekday / 7),
        math.cos(2 * math.pi * weekday / 7),
        math.sin(2 * math.pi * hour / 24),
        math.cos(2 * math.pi * hour / 24),
        float(bool(int(row["paid"]))),
    ]
    return values + [float(row["format"] == item) for item in FORMATS]


def _solve(matrix: list[list[float]], vector: list[float]) -> list[float]:
    augmented = [row[:] + [value] for row, value in zip(matrix, vector)]
    for column in range(len(vector)):
        pivot = max(range(column, len(vector)), key=lambda row: abs(augmented[row][column]))
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        divisor = augmented[column][column]
        if abs(divisor) < 1e-12:
            raise ValueError("Training matrix is singular")
        augmented[column] = [value / divisor for value in augmented[column]]
        for row in range(len(vector)):
            if row == column:
                continue
            factor = augmented[row][column]
            augmented[row] = [value - factor * base for value, base in zip(augmented[row], augmented[column])]
    return [row[-1] for row in augmented]


def _ridge(rows: list[dict[str, Any]], target: str, penalty: float = 1.0) -> list[float]:
    samples = [(_features(row), math.log1p(float(row[target]))) for row in rows]
    width = len(samples[0][0])
    matrix = [[0.0] * width for _ in range(width)]
    vector = [0.0] * width
    for features, outcome in samples:
        for i in range(width):
            vector[i] += features[i] * outcome
            for j in range(width):
                matrix[i][j] += features[i] * features[j]
    for i in range(1, width):
        matrix[i][i] += penalty
    return _solve(matrix, vector)


def _quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    return ordered[round((len(ordered) - 1) * probability)]


def _predict_log(coefficients: list[float], row: dict[str, Any]) -> float:
    return sum(coefficient * value for coefficient, value in zip(coefficients, _features(row)))


def load_rows(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        delimiter = ";" if sample.partition("\n")[0].count(";") > sample.partition("\n")[0].count(",") else ","
        reader = csv.DictReader(handle, delimiter=delimiter)
        public_source = "Page total likes" in (reader.fieldnames or [])
        owned_required = {"followers", "format", "category", "month", "weekday", "hour", "paid", "reach", "interactions"}
        owned_allowed = owned_required | {"content_id", "platform", "state", "published_at"}
        if not public_source:
            fields = set(reader.fieldnames or [])
            if not owned_required.issubset(fields) or fields - owned_allowed:
                raise ValueError(f"Owned CSV must use only the aggregate training contract; invalid fields={sorted(fields - owned_allowed)}")
        rows = []
        for raw in reader:
            try:
                source = raw if not public_source else {
                    "followers": raw["Page total likes"], "format": raw["Type"], "category": raw["Category"],
                    "month": raw["Post Month"], "weekday": raw["Post Weekday"], "hour": raw["Post Hour"],
                    "paid": raw["Paid"], "reach": raw["Lifetime Post Total Reach"], "interactions": raw["Total Interactions"],
                }
                rows.append({
                    "followers": float(source["followers"]), "format": source["format"], "category": int(source["category"]),
                    "month": int(source["month"]), "weekday": int(source["weekday"]), "hour": int(source["hour"]),
                    "paid": int(float(source["paid"] or 0)), "reach": float(source["reach"]), "interactions": float(source["interactions"]),
                })
            except (TypeError, ValueError):
                continue
    if len(rows) < 100:
        raise ValueError("At least 100 valid aggregate observations are required for training")
    return rows


def train(rows: list[dict[str, Any]]) -> dict[str, Any]:
    split = max(100, int(len(rows) * .8))
    training, holdout = rows[:split], rows[split:]
    models: dict[str, Any] = {}
    for target in ("reach", "interactions"):
        coefficients = _ridge(training, target)
        residuals = [math.log1p(float(row[target])) - _predict_log(coefficients, row) for row in training]
        models[target] = {"coefficients": coefficients, "residual_p10": _quantile(residuals, .1), "residual_p90": _quantile(residuals, .9)}
    errors, covered = [], 0
    for row in holdout:
        forecast = _forecast_values(models, row)
        errors.append(abs(forecast["interactions"]["expected"] - row["interactions"]))
        covered += forecast["interactions"]["low"] <= row["interactions"] <= forecast["interactions"]["high"]
    rates = sorted(row["interactions"] / max(row["reach"], 1) for row in training)
    return {
        "schema_version": 1,
        "source": "UCI Facebook Metrics (Moro et al., 2016)",
        "scope": "historical global Facebook page baseline; not Florida-specific",
        "training_rows": len(training),
        "holdout_rows": len(holdout),
        "holdout_interactions_mae": round(sum(errors) / max(len(errors), 1), 2),
        "holdout_interval_coverage": round(covered / max(len(holdout), 1), 3),
        "models": models,
        "engagement_rate_percentiles": {"p25": _quantile(rates, .25), "p50": _quantile(rates, .5), "p75": _quantile(rates, .75)},
    }


def _forecast_values(models: dict[str, Any], row: dict[str, Any]) -> dict[str, dict[str, int]]:
    output = {}
    for target, model in models.items():
        center = _predict_log(model["coefficients"], row)
        output[target] = {
            "low": max(0, round(math.expm1(center + model["residual_p10"]))),
            "expected": max(0, round(math.expm1(center))),
            "high": max(0, round(math.expm1(center + model["residual_p90"]))),
        }
    return output


@dataclass(frozen=True)
class Forecaster:
    artifact: dict[str, Any]

    @classmethod
    def load(cls, path: Path) -> "Forecaster":
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def forecast(self, row: dict[str, Any], country: str, state: str | None) -> dict[str, Any]:
        values = _forecast_values(self.artifact["models"], row)
        expected_rate = values["interactions"]["expected"] / max(values["reach"]["expected"], 1)
        percentiles = self.artifact["engagement_rate_percentiles"]
        score = 35 if expected_rate < percentiles["p25"] else 55 if expected_rate < percentiles["p50"] else 72 if expected_rate < percentiles["p75"] else 86
        requested = f"{country.upper()}{'-' + state.upper() if state else ''}/facebook/{row['format'].lower()}"
        alternatives = {
            "format": "Video" if row["format"] != "Video" else "Photo",
            "paid": 0 if int(row["paid"]) else 1,
            "hour": (int(row["hour"]) + 4) % 24,
            "weekday": int(row["weekday"]) % 7 + 1,
            "month": int(row["month"]) % 12 + 1,
            "category": int(row["category"]) % 3 + 1,
            "followers": round(float(row["followers"]) * 1.25),
        }
        sensitivity = []
        for field, comparison in alternatives.items():
            changed = {**row, field: comparison}
            expected = _forecast_values(self.artifact["models"], changed)["interactions"]["expected"]
            delta = expected - values["interactions"]["expected"]
            sensitivity.append({"field": field, "comparison": comparison, "expected_interactions": expected, "delta_interactions": delta, "direction": "up" if delta > 0 else "down" if delta < 0 else "flat"})
        return {
            "score": score,
            "forecast": values,
            "confidence": "low",
            "requested_cohort": requested,
            "resolved_cohort": "global/facebook/public-historical",
            "fallback_depth": 3,
            "model_scope": self.artifact["scope"],
            "evidence": {"source": self.artifact["source"], "training_rows": self.artifact["training_rows"], "holdout_mae": self.artifact["holdout_interactions_mae"], "interval_coverage": self.artifact["holdout_interval_coverage"]},
            "input_sensitivity": sorted(sensitivity, key=lambda item: abs(item["delta_interactions"]), reverse=True),
            "warning": f"This range is a historical public baseline, not a promise or a {state.upper() + '-local' if state else 'geography-specific'} estimate. Add owned aggregate outcomes before campaign decisions.",
        }
