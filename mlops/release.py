"""python -m mlops.release status | promote VERSION [--drill] | rollback"""
import argparse
import json
import sys

from app.matcher import load_config
from app.state import read_state, set_current
from mlops.evaluate import gate


def promote(version: str, drill: bool = False) -> bool:
    result = gate(version)
    if not result["passed"] and not drill:
        print(f"BLOCKED {version}: " + "; ".join(result["reasons"]))
        return False
    set_current(version, "drill-bypass" if not result["passed"] else "promote")
    print(f"LIVE: {version}" + ("" if result["passed"] else "  (WARNING: gate bypassed for drill)"))
    return True


def rollback() -> str:
    state = read_state()
    # Last version that was promoted through the gate and is not the one now live.
    good = [h["to"] for h in state["history"] if h["action"] == "promote" and h["to"] != state["current"]]
    target = good[-1] if good else "1.0.0"
    load_config(target)
    set_current(target, "rollback")
    print(f"ROLLED BACK: {state['current']} -> {target}")
    return target


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["status", "promote", "rollback"])
    p.add_argument("version", nargs="?")
    p.add_argument("--drill", action="store_true", help="bypass the gate to rehearse an incident")
    a = p.parse_args()
    if a.command == "status":
        print(json.dumps(read_state(), indent=2))
    elif a.command == "rollback":
        rollback()
    elif not a.version:
        p.error("promote needs a VERSION")
    else:
        return 0 if promote(a.version, a.drill) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
