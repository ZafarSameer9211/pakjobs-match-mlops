"""Log one MLflow run per model version and write a comparison report."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import mlflow

from app.matcher import load_config
from mlops.evaluate import THRESHOLDS, evaluate

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ["1.0.0", "1.1.0", "1.2.0"]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def git_commit() -> str:
    r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() or "uncommitted"


def main() -> None:
    mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
    if not mlflow.get_experiment_by_name("skill-match"):
        mlflow.create_experiment("skill-match", artifact_location=(ROOT / "mlartifacts").as_uri())
    mlflow.set_experiment("skill-match")
    rows = []
    for v in VERSIONS:
        config, (metrics, preds) = load_config(v), evaluate(v)
        config_file = ROOT / "configs" / f"match-{v}.json"
        versions = {
            "git_commit": git_commit(),
            "app_version": (ROOT / "VERSION").read_text().strip(),
            "data_sha256": sha(ROOT / "data" / "golden.jsonl"),
            "vocab_sha256": sha(ROOT / "data" / "skills.json"),
            "config_sha256": sha(config_file),
        }
        with mlflow.start_run(run_name=f"match-{v}"):
            mlflow.log_params({"model_version": v, "use_aliases": config["use_aliases"],
                               "threshold": config["threshold"]})
            mlflow.set_tags(versions)
            mlflow.log_metrics(metrics)
            mlflow.log_artifact(str(config_file))
            mlflow.log_artifact(str(ROOT / "data" / "golden.jsonl"))
            with tempfile.TemporaryDirectory() as d:
                f = Path(d) / "predictions.json"
                f.write_text(json.dumps(preds, indent=2))
                mlflow.log_artifact(str(f))
        rows.append((v, config, metrics, versions))
    lines = ["# MLflow run comparison", "",
             "| Model | Aliases | Threshold | Accuracy | Skill F1 | Meets thresholds | Git | Data hash | Config hash |",
             "|---|---|---|---|---|---|---|---|---|"]
    for v, c, m, t in rows:
        ok = all(m[k] >= x for k, x in THRESHOLDS.items())
        lines.append(f"| {v} | {c['use_aliases']} | {c['threshold']} | {m['accuracy']:.3f} | {m['skill_f1']:.3f} | "
                     f"{'yes' if ok else 'no'} | {t['git_commit']} | {t['data_sha256']} | {t['config_sha256']} |")
    report = "\n".join(lines) + "\n"
    (ROOT / "reports" / "mlflow_comparison.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
