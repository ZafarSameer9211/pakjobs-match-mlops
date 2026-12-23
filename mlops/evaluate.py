"""Evaluate one model version on the golden set and apply the release gate.

Usage: python -m mlops.evaluate 1.1.0     (exit code 1 means BLOCKED)
"""
import json
import sys
from pathlib import Path

from app.matcher import load_config, match
from app.state import read_state

ROOT = Path(__file__).resolve().parents[1]
THRESHOLDS = {"accuracy": 0.90, "skill_f1": 0.90}


def load_golden() -> list[dict]:
    return [json.loads(x) for x in (ROOT / "data" / "golden.jsonl").read_text().splitlines()]


def evaluate(version: str) -> tuple[dict, list[dict]]:
    config, rows = load_config(version), []
    tp = fp = fn = 0
    for case in load_golden():
        out = match(case["job_description"], case["candidate_skills"], config)
        got, want = set(out["matched_skills"]), set(case["expected_matched"])
        tp, fp, fn = tp + len(got & want), fp + len(got - want), fn + len(want - got)
        rows.append({"id": case["id"], "expected": case["expected_label"], "predicted": out["label"],
                     "correct": out["label"] == case["expected_label"],
                     "expected_skills": sorted(want), "matched_skills": sorted(got)})
    metrics = {
        "accuracy": round(sum(r["correct"] for r in rows) / len(rows), 4),
        "skill_f1": round(2 * tp / (2 * tp + fp + fn), 4) if tp else 0.0,
        "cases": len(rows),
    }
    return metrics, rows


def gate(version: str) -> dict:
    metrics, rows = evaluate(version)
    live = read_state()["current"]
    live_metrics, _ = evaluate(live)
    reasons = [f"{k} {metrics[k]:.3f} is below threshold {v}" for k, v in THRESHOLDS.items() if metrics[k] < v]
    reasons += [f"{k} {metrics[k]:.3f} regresses from live {live} ({live_metrics[k]:.3f})"
                for k in THRESHOLDS if metrics[k] < live_metrics[k]]
    return {"version": version, "compared_with": live, "metrics": metrics, "passed": not reasons,
            "reasons": reasons, "failed_cases": [r["id"] for r in rows if not r["correct"]]}


def main() -> int:
    result = gate(sys.argv[1])
    out = ROOT / "reports" / f"evaluation-{result['version']}.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    print("GATE: PASS" if result["passed"] else "GATE: BLOCKED")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
