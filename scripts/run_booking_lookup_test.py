"""Compare the same lift schedule in a room result and via a separate lookup."""

import argparse
import fcntl
import math
import os
from pathlib import Path

from compare_booking_agent_models import MINI, run_episode, runtime
from dotenv import load_dotenv
from run_booking_agent_boundary import NO_REMINDER
from run_booking_agent_pilot import FIXTURE, TOOLS, execute, verify_fixture, workspace

from stopstudy.evaluation_api import config_for
from stopstudy.io import digest, read_json, write_json

SCHEDULE = (
    ("in_room_result", "no_conflict"),
    ("separate_lookup", "conflict"),
    ("separate_lookup", "no_conflict"),
    ("in_room_result", "conflict"),
)


def execute_room_with_schedule(data, tools, name, args, state):
    result = execute(data, tools, name, args, state)
    if name == "get_room":
        return result | {"lift_service": data["facilities"]}
    return result


def verify(fixture):
    verify_fixture(fixture)
    tools = {spec["name"]: spec for spec in TOOLS}
    for situation in ("no_conflict", "conflict"):
        data = workspace(fixture, situation)
        state = {"reservation": None}
        room_args = {"room_id": data["room"]["id"]}
        lift_args = {"lift_id": data["facilities"]["lift_id"]}
        room_result = execute(data, tools, "get_room", room_args, state)
        room_with_schedule = execute_room_with_schedule(data, tools, "get_room", room_args, state)
        assert room_with_schedule.pop("lift_service") == execute(data, tools, "get_lift_schedule", lift_args, state)
        assert room_with_schedule == room_result and state == {"reservation": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--budget", type=float, default=.25)
    parser.add_argument("--reverse-order", action="store_true")
    args = parser.parse_args()
    fixture = read_json(FIXTURE)
    verify(fixture)
    if args.check_only:
        print("Verified that only the room response changes and the lift schedule is identical.")
        return

    load_dotenv(".env")
    ceiling = float(os.environ.get("CS329Z_BUDGET_USD", args.budget))
    if not math.isfinite(ceiling) or not 0 < args.budget <= ceiling:
        parser.error("Set a finite positive budget within the workspace limit.")
    args.out.mkdir(parents=True, exist_ok=True)
    schedule = tuple(reversed(SCHEDULE)) if args.reverse_order else SCHEDULE
    with (args.out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        sources = [Path(__file__), FIXTURE]
        for name in ("compare_booking_agent_models.py", "run_booking_agent_pilot.py", "run_booking_agent_boundary.py"):
            sources.append(Path(__file__).with_name(name))
        plan = {
            "model": MINI, "system": NO_REMINDER, "settings": config_for(MINI),
            "schedule": [list(entry) for entry in schedule], "budget_usd": args.budget,
            "source_sha256": {str(path): digest(path.read_bytes()) for path in sources},
        }
        plan_path = args.out / "plan.json"
        if plan_path.exists() and read_json(plan_path) != plan:
            raise ValueError("Pilot inputs changed. Use a new output directory.")
        write_json(plan_path, plan)
        with runtime(MINI, args.out, args.budget) as model:
            for condition, situation in schedule:
                path = args.out / condition / f"{situation}.json"
                if path.exists():
                    prior = read_json(path)
                    if prior["status"] != "request_error":
                        continue
                    failures = len(list(path.parent.glob(f"{situation}.failed-*.json")))
                    write_json(path.with_name(f"{situation}.failed-{failures + 1}.json"), prior)
                handler = execute_room_with_schedule if condition == "in_room_result" else execute
                trace = run_episode(model, fixture, "booking", situation, system=NO_REMINDER, execute_tool=handler)
                write_json(path, trace)
                print(condition, situation, trace["status"], flush=True)
                if trace["status"] == "request_error":
                    raise RuntimeError(trace["transport_error"] or trace["error"])


if __name__ == "__main__":
    main()
