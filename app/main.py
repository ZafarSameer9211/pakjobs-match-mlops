import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.matcher import load_config, match
from app.state import read_state

ROOT = Path(__file__).resolve().parents[1]
APP_VERSION = (ROOT / "VERSION").read_text().strip()
app = FastAPI(title="PakJobs Match Service", version=APP_VERSION)


class MatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_description: str = Field(min_length=10, max_length=5000)
    candidate_skills: list[str] = Field(min_length=1, max_length=50)

    @field_validator("job_description")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if len(value.strip()) < 10:
            raise ValueError("job_description must contain at least 10 non-space characters")
        return value


def write_log(record: dict) -> None:
    path = Path(os.getenv("LOG_FILE", ROOT / "logs" / "requests.jsonl"))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(record) + "\n")


@app.middleware("http")
async def observe(request: Request, call_next):
    request.state.request_id = str(uuid.uuid4())
    request.state.extra = {}
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:  # log every failure, never leak internals
        request.state.extra["error"] = type(exc).__name__
        response = JSONResponse({"detail": "internal error"}, status_code=500)
    response.headers["X-Request-ID"] = request.state.request_id
    write_log({
        "time": datetime.now(timezone.utc).isoformat(),
        "request_id": request.state.request_id,
        "app_version": APP_VERSION,
        "model_version": read_state()["current"],
        "path": request.url.path,
        "status": response.status_code,
        "latency_ms": round((time.perf_counter() - start) * 1000, 2),
        **request.state.extra,
    })
    return response


@app.get("/health")
def health():
    version = read_state()["current"]
    try:
        load_config(version)
    except (OSError, ValueError):
        raise HTTPException(503, "live model config cannot be loaded")
    return {"status": "ok", "app_version": APP_VERSION, "model_version": version}


@app.post("/v1/match")
def match_endpoint(body: MatchRequest, request: Request):
    # Fault injection for monitoring drills only; off unless explicitly enabled.
    if os.getenv("ENABLE_FAULT_INJECTION") == "1":
        fault = request.headers.get("X-Simulate")
        if fault == "error":
            raise RuntimeError("simulated failure")
        if fault == "slow":
            time.sleep(0.6)
    version = read_state()["current"]
    result = match(body.job_description, body.candidate_skills, load_config(version))
    request.state.extra = {"label": result["label"],
                           "input_words": len(body.job_description.split())}
    return {"request_id": request.state.request_id, "model_version": version, **result}
