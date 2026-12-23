"""Send traffic to a running service.

python -m monitoring.simulate --mode mixed    60 requests with invalid, failing and slow ones
python -m monitoring.simulate --mode normal   40 golden-set requests
python -m monitoring.simulate --mode drifted  40 long cloud/DevOps adverts
"""
import argparse

import httpx

from mlops.evaluate import load_golden

DRIFT_AD = ("We are a fast growing software company looking for a senior platform engineer to run "
            "Docker and Kubernetes on AWS, automate releases with Git, write Python tooling, mentor "
            "junior staff, join the on call rota and improve reliability across many production services.")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8000")
    p.add_argument("--mode", choices=["mixed", "normal", "drifted"], default="mixed")
    a = p.parse_args()
    golden = load_golden()
    total = 60 if a.mode == "mixed" else 40
    codes: dict[int, int] = {}
    with httpx.Client(base_url=a.url, timeout=10) as client:
        for i in range(total):
            case = golden[i % len(golden)]
            body = {k: case[k] for k in ("job_description", "candidate_skills")}
            headers = {}
            if a.mode == "drifted":
                body = {"job_description": DRIFT_AD, "candidate_skills": ["python", "git"]}
            elif a.mode == "mixed":
                if i % 15 == 3:
                    body = {"job_description": "short", "candidate_skills": []}
                elif i % 20 == 7:
                    headers = {"X-Simulate": "error"}
                elif i % 10 == 9:
                    headers = {"X-Simulate": "slow"}
            r = client.post("/v1/match", json=body, headers=headers)
            codes[r.status_code] = codes.get(r.status_code, 0) + 1
    print(f"mode={a.mode} sent={total} status_counts={codes}")


if __name__ == "__main__":
    main()
