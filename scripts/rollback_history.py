"""Local rollback history for normalized deployment events."""

import argparse
import json
from pathlib import Path

TRANSITIONS = {
    "STARTED": {"SUCCEEDED", "FAILED", "ALARM_STOPPED"},
    "FAILED": {"ROLLBACK_STARTED"},
    "ALARM_STOPPED": {"ROLLBACK_STARTED"},
    "ROLLBACK_STARTED": {"ROLLED_BACK", "ROLLBACK_FAILED"},
    "SUCCEEDED": set(),
    "ROLLED_BACK": set(),
    "ROLLBACK_FAILED": set(),
}


def apply_event(history: list[dict[str, str]], event: dict[str, str]) -> list[dict[str, str]]:
    required = {"deployment_id", "state", "timestamp", "version"}
    if not required <= event.keys() or not all(event[key] for key in required):
        raise ValueError("Deployment ID, state, timestamp and version are required")
    state = event["state"]
    if state not in TRANSITIONS:
        raise ValueError("Unknown deployment state")
    previous = [item for item in history if item["deployment_id"] == event["deployment_id"]]
    if previous and previous[-1] == event:
        return history
    if not previous and state != "STARTED":
        raise ValueError("First state must be STARTED")
    if previous and state not in TRANSITIONS[previous[-1]["state"]]:
        raise ValueError("Invalid deployment state transition")
    return [*history, dict(event)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path)
    parser.add_argument("event", type=Path)
    args = parser.parse_args()
    history = json.loads(args.history.read_text(encoding="utf-8")) if args.history.exists() else []
    event = json.loads(args.event.read_text(encoding="utf-8"))
    updated = apply_event(history, event)
    args.history.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
