import json

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
GOOD = {"job_description": "Python and SQL developer", "candidate_skills": ["python", "sql"]}


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_valid_request():
    r = client.post("/v1/match", json=GOOD)
    assert r.status_code == 200 and r.json()["label"] == "match"
    assert r.headers["X-Request-ID"] == r.json()["request_id"]


@pytest.mark.parametrize("body", [
    {}, {**GOOD, "candidate_skills": []}, {**GOOD, "job_description": "          "},
    {**GOOD, "extra": 1}, {**GOOD, "candidate_skills": "python"},
])
def test_invalid_requests(body):
    assert client.post("/v1/match", json=body).status_code == 422


def test_log_fields(isolated_files):
    client.post("/v1/match", json=GOOD)
    record = json.loads((isolated_files / "requests.jsonl").read_text().splitlines()[-1])
    assert {"request_id", "app_version", "model_version", "status", "latency_ms"} <= record.keys()


def test_server_error_is_handled(monkeypatch):
    monkeypatch.setenv("ENABLE_FAULT_INJECTION", "1")
    r = client.post("/v1/match", json=GOOD, headers={"X-Simulate": "error"})
    assert r.status_code == 500 and r.json() == {"detail": "internal error"}
