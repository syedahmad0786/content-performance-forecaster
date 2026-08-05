from __future__ import annotations

import json
import logging
import time
import uuid
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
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
LOGGER = logging.getLogger("portfolio.observability")
LOGGER.setLevel(logging.INFO)


@app.middleware("http")
async def observability(request: Request, call_next):
    trace_id = request.headers.get("X-Trace-ID") or uuid.uuid4().hex
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        LOGGER.exception(json.dumps({"event": "http_error", "service": "content-performance-forecaster", "trace_id": trace_id, "route": request.url.path, "method": request.method, "duration_ms": round((time.perf_counter() - started) * 1000, 1), "error_type": type(exc).__name__}))
        raise
    response.headers.update({"X-Trace-ID": trace_id, "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "strict-origin-when-cross-origin"})
    LOGGER.info(json.dumps({"event": "http_request", "service": "content-performance-forecaster", "trace_id": trace_id, "route": request.url.path, "method": request.method, "status": response.status_code, "duration_ms": round((time.perf_counter() - started) * 1000, 1)}))
    return response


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
