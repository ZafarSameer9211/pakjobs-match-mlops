"""Post-rollback checks against the running service. Exit 1 if any check fails."""
import argparse
import sys

import httpx

from mlops.evaluate import load_golden


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8000")
    p.add_argument("--expect", required=True, help="model version that should be live")
    a = p.parse_args()
    with httpx.Client(base_url=a.url, timeout=10) as client:
        health = client.get("/health").json()
        hits = 0
        golden = load_golden()
        for case in golden:
            r = client.post("/v1/match", json={k: case[k] for k in ("job_description", "candidate_skills")})
            hits += r.status_code == 200 and r.json()["label"] == case["expected_label"]
        invalid = client.post("/v1/match", json={}).status_code
    checks = {
        "health ok": health.get("status") == "ok",
        f"live version is {a.expect}": health.get("model_version") == a.expect,
        f"live accuracy {hits}/{len(golden)} >= 0.90": hits / len(golden) >= 0.90,
        "invalid input rejected with 422": invalid == 422,
    }
    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}  {name}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
