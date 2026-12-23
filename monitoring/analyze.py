"""Compute error rate, P95 latency, match rate and input drift from request logs.

python -m monitoring.analyze [--log logs/requests.jsonl] [--name report]
Exit code 2 means at least one alert fired.
"""
import argparse
import json
import math
import sys
from pathlib import Path

from mlops.evaluate import load_golden

ROOT = Path(__file__).resolve().parents[1]
LIMITS = {"error_rate": 0.05, "p95_latency_ms": 300, "match_rate": 0.80, "psi": 0.2}
EDGES = [6, 8, 12, 20]  # upper bounds (words) of the first four bins


def p95(values: list[float]) -> float:
    """Nearest-rank 95th percentile."""
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1]


def shares(lengths: list[int]) -> list[float]:
    counts = [0] * (len(EDGES) + 1)
    for n in lengths:
        counts[sum(n > e for e in EDGES)] += 1
    return [c / len(lengths) for c in counts]


def psi(reference: list[int], current: list[int]) -> float:
    """Population Stability Index of job-advert length; above 0.2 is treated as drift."""
    eps = 1e-4
    return sum((max(c, eps) - max(r, eps)) * math.log(max(c, eps) / max(r, eps))
               for r, c in zip(shares(reference), shares(current)))


def analyze(records: list[dict]) -> dict:
    calls = [r for r in records if r["path"] == "/v1/match"]
    if not calls:
        raise ValueError("no /v1/match requests in the log")
    ok = [r for r in calls if "label" in r]
    reference = [len(c["job_description"].split()) for c in load_golden()]
    m = {
        "requests": len(calls),
        "error_rate": round(sum(r["status"] >= 400 for r in calls) / len(calls), 4),
        "server_error_rate": round(sum(r["status"] >= 500 for r in calls) / len(calls), 4),
        "p95_latency_ms": round(p95([r["latency_ms"] for r in calls]), 2),
        "match_rate": round(sum(r["label"] == "match" for r in ok) / len(ok), 4) if ok else 0.0,
        "psi": round(psi(reference, [r["input_words"] for r in ok]), 4) if ok else 0.0,
        "model_versions": sorted({r["model_version"] for r in calls}),
    }
    m["alerts"] = [f"ALERT {k}: {m[k]} > {v}" for k, v in LIMITS.items() if m[k] > v]
    return m


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--log", default=str(ROOT / "logs" / "requests.jsonl"))
    p.add_argument("--name", default="monitoring")
    a = p.parse_args()
    result = analyze([json.loads(x) for x in Path(a.log).read_text().splitlines()])
    (ROOT / "reports" / f"{a.name}.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return 2 if result["alerts"] else 0


if __name__ == "__main__":
    sys.exit(main())
