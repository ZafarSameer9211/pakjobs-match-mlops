"""Which model version is live. A small JSON file acts as the release registry."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = {"current": "1.0.0", "previous": None, "history": []}


def state_path() -> Path:
    return Path(os.getenv("STATE_FILE", ROOT / "releases" / "state.json"))


def read_state() -> dict:
    path = state_path()
    return json.loads(path.read_text()) if path.exists() else {**DEFAULT, "history": []}


def set_current(version: str, action: str) -> dict:
    state = read_state()
    state["previous"], state["current"] = state["current"], version
    state["history"].append(
        {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "action": action, "from": state["previous"], "to": version}
    )
    state_path().write_text(json.dumps(state, indent=2) + "\n")
    return state
