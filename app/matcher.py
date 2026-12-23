"""Local, deterministic job-to-skills matcher (no external model or API key)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = json.loads((ROOT / "data" / "skills.json").read_text())


def load_config(version: str) -> dict:
    return json.loads((ROOT / "configs" / f"match-{version}.json").read_text())


def _found(term: str, text: str) -> bool:
    # Custom boundaries so "java" does not match "javascript" and "c++" still works.
    return re.search(rf"(?<![\w+#]){re.escape(term)}(?![\w+#])", text) is not None


def extract_skills(text: str, use_aliases: bool) -> set[str]:
    text = text.lower()
    return {
        name
        for name, aliases in SKILLS.items()
        if any(_found(t, text) for t in [name, *(aliases if use_aliases else [])])
    }


def match(job_description: str, candidate_skills: list[str], config: dict) -> dict:
    aliases = config["use_aliases"]
    required = extract_skills(job_description, aliases)
    offered = extract_skills(" , ".join(candidate_skills), aliases)
    matched = required & offered
    score = len(matched) / len(required) if required else 0.0
    return {
        "label": "match" if required and score >= config["threshold"] else "no_match",
        "score": round(score, 3),
        "matched_skills": sorted(matched),
        "missing_skills": sorted(required - offered),
    }
