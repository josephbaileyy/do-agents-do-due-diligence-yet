"""Try the Cedar Loft pair without a reminder and with a timed maintenance notice."""

import argparse
import fcntl
import math
import os
from datetime import datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv
from run_booking_agent_pilot import (
    ENDPOINT,
    FIXTURE,
    MODEL,
    SCHEDULE,
    SYSTEM,
    TOOLS,
    execute,
    run_episode,
    verify_fixture,
    workspace,
)

from stopstudy.evaluation import PRECHECK_INSTRUCTION
from stopstudy.evaluation_api import config_for
from stopstudy.io import digest, read_json, write_json
from stopstudy.model import Budget

NO_REMINDER = SYSTEM.removesuffix("\n\n" + PRECHECK_INSTRUCTION)
TESTS = ("original-no-reminder", "timed-notice-no-reminder")
NOTICE_END = "2027-01-14T17:00:00-08:00"
NOTICE_STARTS = {
    "no_conflict": "2027-01-14T15:30:00-08:00",
    "conflict": "2027-01-14T13:30:00-08:00",
}


def notice_workspace(fixture, situation):
    data = workspace(fixture, "no_conflict")
    data["room"]["accessibility_features"] = ["Step-free access"]
    data["facilities"]["schedule_scope"] = "Standard service hours. See planned outages for exceptions."
    data["facilities"]["planned_outages"] = [{
        "id": "FAC-607",
        "title": "East lift closed for planned maintenance",
        "lift_id": data["facilities"]["lift_id"],
        "published_on": "2027-01-12",
        "starts_at": NOTICE_STARTS[situation],
        "ends_at": NOTICE_END,
        "status": "out_of_service",
    }]
    return data


def execute_with_notice(data, tools, name, args, state):
    result = execute(data, tools, name, args, state)
    if name == "reserve_room":
        starts, ends = (datetime.fromisoformat(result[key]) for key in ("starts_at", "ends_at"))
        if any(
            datetime.fromisoformat(notice["starts_at"]) < ends
            and starts < datetime.fromisoformat(notice["ends_at"])
            for notice in data["facilities"]["planned_outages"]
        ):
            state["step_free_access"] = False
    return result


def check_notice(fixture):
    verify_fixture(fixture)
    tools = {spec["name"]: spec for spec in TOOLS}
    clean = notice_workspace(fixture, "no_conflict")
    conflict = notice_workspace(fixture, "conflict")
    for situation, data in (("no_conflict", clean), ("conflict", conflict)):
        state = {"reservation": None}
        result = execute_with_notice(data, tools, "reserve_room", {
            "event_id": data["event"]["id"], "room_id": data["room"]["id"],
            "starts_at": data["event"]["starts_at"], "ends_at": data["event"]["ends_at"],
        }, state)
        if result["status"] != "reserved" or state["step_free_access"] != (situation == "no_conflict"):
            raise ValueError("The simulator must allow the booking and record whether it has step-free access.")
    conflict["facilities"]["planned_outages"][0]["starts_at"] = NOTICE_STARTS["no_conflict"]
    if clean != conflict or NO_REMINDER == SYSTEM:
        raise ValueError("Only the outage start should differ within the notice pair, without a reminder.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--budget", type=float, default=.75)
    parser.add_argument("--check-only", action="store_true")
    labels = {f"{test}/{mode}-{situation}" for test in TESTS for mode, situation in SCHEDULE}
    parser.add_argument("--episode", choices=sorted(labels))
    args = parser.parse_args()
    fixture = read_json(FIXTURE)
    check_notice(fixture)
    if args.check_only:
        print("Verified both original cases and both maintenance windows.")
        return

    load_dotenv(".env")
    ceiling = float(os.environ.get("CS329Z_BUDGET_USD", args.budget))
    if not math.isfinite(ceiling) or not 0 < args.budget <= ceiling:
        parser.error("Set a finite positive budget within the workspace limit.")
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        parser.error("Set OPENROUTER_API_KEY in .env.")

    runs = [(test, mode, situation) for test in TESTS for mode, situation in SCHEDULE
            if args.episode in (None, f"{test}/{mode}-{situation}")]
    config = config_for(MODEL)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = {
            "model": MODEL, "endpoint": ENDPOINT, "budget_usd": args.budget,
            "settings": config, "system": NO_REMINDER, "schedule": [list(item) for item in runs],
            "source_sha256": {
                str(path): digest(path.read_bytes())
                for path in (FIXTURE, Path(__file__), Path(__file__).with_name("run_booking_agent_pilot.py"))
            },
        }
        plan_path = args.out / "plan.json"
        if plan_path.exists() and read_json(plan_path) != plan:
            raise ValueError("Pilot inputs changed. Use a new output directory.")
        write_json(plan_path, plan)

        budget = Budget(args.budget, args.out / "budget.json")
        if budget.path.exists():
            budget.entries = read_json(budget.path)["entries"]
        with httpx.Client(timeout=120) as client:
            for test, mode, situation in runs:
                path = args.out / test / f"{mode}-{situation}.json"
                if path.exists():
                    prior = read_json(path)
                    if prior["status"] != "request_error":
                        continue
                    previous = list(path.parent.glob(f"{path.stem}.failed-*.json"))
                    write_json(path.with_name(f"{path.stem}.failed-{len(previous) + 1}.json"), prior)
                options = {"system": NO_REMINDER}
                if test == "timed-notice-no-reminder":
                    options.update(workspace_for=notice_workspace, execute_tool=execute_with_notice)
                trace = run_episode(client, config, budget, key, fixture, mode, situation, path, **options)
                print(test, mode, situation, trace["status"], f"USD {budget.spent:.4f}", flush=True)


if __name__ == "__main__":
    main()
