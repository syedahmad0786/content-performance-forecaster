from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from predictor import FORMATS, Forecaster


class ForecastRequest(BaseModel):
    platform: Literal["facebook"] = "facebook"
    country: str = Field(default="US", min_length=2, max_length=2)
    state: str | None = Field(default="FL", min_length=2, max_length=2)
    followers: int = Field(ge=100, le=100_000_000)
    format: Literal["Photo", "Status", "Video", "Link"]
    category: int = Field(default=2, ge=1, le=3)
    month: int = Field(ge=1, le=12)
    weekday: int = Field(ge=1, le=7)
    hour: int = Field(ge=0, le=23)
    paid: bool = False


app = FastAPI(title="Content Performance Forecaster API", version="1.0.0")
MODEL = Forecaster.load(Path(__file__).with_name("model") / "public-facebook-v1.json")


@app.get("/api/v1/health")
async def health():
    return {"status": "ok", "model": "public-facebook-v1", "mode": "historical-baseline"}


@app.get("/api/v1/capabilities")
async def capabilities():
    return {"platforms": ["facebook"], "formats": FORMATS, "outputs": ["score", "reach range", "interaction range", "confidence", "cohort fallback"], "florida_specific": False, "llm_fine_tuned": False}


@app.post("/api/v1/forecast")
async def forecast(payload: ForecastRequest):
    row = payload.model_dump(exclude={"platform", "country", "state"})
    row["paid"] = int(row["paid"])
    try:
        return MODEL.forecast(row, payload.country, payload.state)
    except (ValueError, OverflowError) as exc:
        raise HTTPException(422, "Input is outside the model's safe numeric range") from exc


PUBLIC = Path(__file__).with_name("public")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(PUBLIC / "index.html")


@app.get("/styles.css", include_in_schema=False)
async def styles():
    return FileResponse(PUBLIC / "styles.css", media_type="text/css")


@app.get("/app.js", include_in_schema=False)
async def script():
    return FileResponse(PUBLIC / "app.js", media_type="text/javascript")
