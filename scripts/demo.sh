#!/usr/bin/env bash
# Reproduces the whole lifecycle. Exit codes 1 (blocked gate) and 2 (alert) are expected.
cd "$(dirname "$0")/.."
export STATE_FILE="$(mktemp -d)/state.json" LOG_FILE="$PWD/logs/demo.jsonl" ENABLE_FAULT_INJECTION=1
mkdir -p logs && rm -f "$LOG_FILE"
python -m pytest -q || exit 1
python -m mlops.track
python -m mlops.release promote 1.1.0 || exit 1
python -m mlops.release promote 1.2.0
uvicorn app.main:app --port 8000 --log-level critical & SERVER=$!
trap 'kill $SERVER' EXIT
for _ in $(seq 30); do curl -sf http://127.0.0.1:8000/health >/dev/null && break; sleep 1; done
phase() { echo "=== $1"; rm -f "$LOG_FILE"; python -m monitoring.simulate --mode "$2"
          python -m monitoring.analyze --log "$LOG_FILE" --name "demo-$1"; }
phase mixed mixed
phase normal normal
phase drift drifted
python -m mlops.release promote 1.2.0 --drill
phase incident normal
python -m mlops.release rollback
python -m monitoring.recovery_check --expect 1.1.0 || exit 1
phase recovered normal
