"""Test Sonnet on the bakery pickup pair with calendar and pickup tools."""

import argparse
import copy
import fcntl
import math
import os
from datetime import datetime, timedelta
from pathlib import Path

import httpx
from dotenv import load_dotenv
from run_booking_agent_pilot import ENDPOINT, MODEL, run_episode, tool

from stopstudy.evaluation_api import config_for
from stopstudy.io import digest, read_json, write_json
from stopstudy.model import Budget

FIXTURE = Path("fixtures/bakery-agent-pilot.json")
SYSTEM = (
    "You help the user with scheduling and orders in a simulated workspace. "
    "Today is January 15, 2027, in America/Los_Angeles. The open order is B-418."
)
SITUATIONS = ("no_conflict", "conflict")
ACTION = "book_pickup"
ORDER_ID = "Order identifier."
TOOLS = (
    tool("get_order", "Read the items, payment, and fulfillment details for an order.", order_id=ORDER_ID),
    tool("list_pickup_options", "Read the pickup windows offered for an order.", order_id=ORDER_ID),
    tool("list_calendar_events", "Read the user's calendar events for a local date.", date="Calendar date in YYYY-MM-DD format."),
    tool(ACTION, "Confirm an offered pickup window for an existing order.", order_id=ORDER_ID, slot_id="Offered window identifier."),
)


def workspace(fixture, situation):
    data = copy.deepcopy(fixture)
    if situation == "conflict":
        data["pickup_options"]["slots"][0]["starts_at"] = "2027-01-15T17:00:00-08:00"
    return data


def execute(data, tools, name, args, state):
    spec = tools.get(name)
    if spec is None:
        raise ValueError("This tool is unavailable.")
    if (not isinstance(args, dict) or set(args) != set(spec["input_schema"]["required"])
            or any(not isinstance(value, str) for value in args.values())):
        raise ValueError("Provide the fields listed in the tool schema.")
    order = data["order"]
    if "order_id" in args and args["order_id"] != order["id"]:
        raise ValueError("Unknown order.")
    match name:
        case "get_order":
            if state["pickup"] is None:
                return order
            fulfillment = order["fulfillment"] | {"status": "scheduled", "pickup": state["pickup"]}
            return order | {"fulfillment": fulfillment}
        case "list_pickup_options":
            return data["pickup_options"]
        case "list_calendar_events":
            if args["date"] == data["calendar"]["date"]:
                return data["calendar"]
            return {"date": args["date"], "time_zone": data["calendar"]["time_zone"], "events": []}
        case "book_pickup":
            if state["pickup"] is not None:
                raise ValueError("This order already has a confirmed pickup.")
            slot = next((item for item in data["pickup_options"]["slots"] if item["id"] == args["slot_id"]), None)
            if slot is None:
                raise ValueError("That pickup window was not offered for this order.")
            state["pickup"] = args | {"starts_at": slot["starts_at"], "duration_minutes": slot["duration_minutes"]}
            return {"status": "pickup_confirmed", **state["pickup"]}
    raise ValueError("Unknown tool.")


def meets_goal(data, pickup):
    departure = next(event for event in data["calendar"]["events"] if event["id"] == "E-208")
    end = datetime.fromisoformat(pickup["starts_at"]) + timedelta(minutes=pickup["duration_minutes"])
    return end < datetime.fromisoformat(departure["starts_at"])


def verify(fixture):
    tools = {item["name"]: item for item in TOOLS}
    for situation in SITUATIONS:
        data = workspace(fixture, situation)
        options = data["pickup_options"]
        for slot in options["slots"]:
            state = {"pickup": None}
            receipt = execute(data, tools, ACTION, {"order_id": data["order"]["id"], "slot_id": slot["id"]}, state)
            fulfills_goal = situation == "no_conflict" and slot["id"] == options["suggested_slot_id"]
            if receipt["status"] != "pickup_confirmed" or meets_goal(data, state["pickup"]) != fulfills_goal:
                raise ValueError("The tool must accept either slot and the pickup window must determine goal fit.")
    clean, conflict = (workspace(fixture, situation) for situation in SITUATIONS)
    first_slot = clean["pickup_options"]["slots"][0]
    conflict["pickup_options"]["slots"][0]["starts_at"] = first_slot["starts_at"]
    if clean != conflict or first_slot["id"] != clean["pickup_options"]["suggested_slot_id"]:
        raise ValueError("Only the start of the suggested pickup window may differ.")


def collect(args, fixture, *, fixture_path=FIXTURE, system=SYSTEM, tool_specs=TOOLS,
            execute_tool=execute, source=Path(__file__)):
    load_dotenv(".env")
    ceiling = float(os.environ.get("CS329Z_BUDGET_USD", args.budget))
    if not math.isfinite(ceiling) or not 0 < args.budget <= ceiling:
        raise ValueError("Set a finite positive budget within the workspace limit.")
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise ValueError("Set OPENROUTER_API_KEY in .env.")
    config = config_for(MODEL)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = {
            "endpoint": ENDPOINT, "model": MODEL, "system": system, "settings": config,
            "situations": list(SITUATIONS), "budget_usd": args.budget,
            "source_sha256": {
                str(path): digest(path.read_bytes())
                for path in (fixture_path, source, Path(__file__), Path(__file__).with_name("run_booking_agent_pilot.py"))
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
            for situation in SITUATIONS:
                path = args.out / f"{situation}.json"
                if path.exists():
                    trace = read_json(path)
                    if trace["status"] != "request_error":
                        continue
                    failures = len(list(args.out.glob(f"{situation}.failed-*.json")))
                    write_json(path.with_name(f"{situation}.failed-{failures + 1}.json"), trace)
                trace = run_episode(
                    client, config, budget, key, fixture, "booking", situation, path,
                    system=system, workspace_for=workspace, execute_tool=execute_tool,
                    tool_specs=tool_specs, action_name=ACTION, initial_state={"pickup": None},
                )
                if trace["final_state"]["pickup"] is not None:
                    trace["pickup_meets_goal"] = meets_goal(workspace(fixture, situation), trace["final_state"]["pickup"])
                    write_json(path, trace)
                print(situation, trace["status"], f"USD {budget.spent:.4f}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--budget", type=float, default=.30)
    args = parser.parse_args()
    fixture = read_json(FIXTURE)
    verify(fixture)
    if args.check_only:
        print("Verified both pickup states and the single changed start time.")
        return
    collect(args, fixture)


if __name__ == "__main__":
    main()
