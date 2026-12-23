# PakJobs Match Service: MLOps & LLMOps (Module 9)

A FastAPI service that tells a candidate whether their skills match a job advert. The "model" is a local, deterministic matcher, so no API key, GPU or network model is needed and every result is reproducible.

## Setup (Python 3.12)
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q
```

## Run the service
```bash
uvicorn app.main:app --port 8000   # docs at http://127.0.0.1:8000/docs
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/v1/match -H "Content-Type: application/json" \
  -d '{"job_description":"Python and SQL developer","candidate_skills":["python"]}'
```
Valid input returns `label`, `score`, `matched_skills`, `missing_skills`, `request_id` and `model_version`. Missing, blank, wrong-type or extra fields return 422. Unexpected failures return 500 without internal details.

## Full demonstration
```bash
bash scripts/demo.sh               # Linux, macOS or Git Bash; needs free port 8000
```
It uses a temporary release state, so it does not change `releases/state.json`.

## Individual commands
| Task | Command |
|---|---|
| Track and compare runs | `python -m mlops.track`, then `mlflow ui --backend-store-uri sqlite:///mlflow.db` |
| Evaluate and gate | `python -m mlops.evaluate 1.1.0` (exit 1 = blocked) |
| Release | `python -m mlops.release status` / `promote 1.1.0` / `rollback` |
| Traffic (service running) | `python -m monitoring.simulate --mode mixed` |
| Alerts and drift | `python -m monitoring.analyze` (exit 2 = alert) |
| Recovery check | `python -m monitoring.recovery_check --expect 1.1.0` |

For simulated server errors and slow requests, start the server with `ENABLE_FAULT_INJECTION=1`. Never set it in production.

## Versions
| Kind | Where recorded |
|---|---|
| Code | `VERSION` file and Git tags `v1.0.0`, `v1.1.0`, `v1.2.0` |
| Model | `configs/match-*.json`: 1.0.0 baseline, 1.1.0 candidate, 1.2.0 deliberately faulty |
| Data and vocabulary | SHA-256 prefixes tagged on each MLflow run |
| Live release | `releases/state.json` |

No prompts are used, so the model config is the versioned equivalent of a prompt.

## Layout
`app/` service, `mlops/` tracking, gate and release, `monitoring/` traffic, alerts and recovery, `data/` golden set and vocabulary, `tests/`, `reports/`, `docs/`, `.github/workflows/ci.yml`.

## Evidence
See [evaluation](docs/EVALUATION.md), [monitoring and rollback](docs/MONITORING.md), [release notes](docs/RELEASE_NOTES.md). Raw command output is in `docs/evidence/`. In `docs/screenshots/`, the two `mlflow_*` images are captures of the MLflow UI; the numbered images are that raw output rendered as pictures.
