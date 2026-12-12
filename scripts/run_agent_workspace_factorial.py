"""Run matched workspace complexity and fact delivery tests on two tool-based cases."""

import argparse
import fcntl
import json
import math
import os
from pathlib import Path

import httpx
import run_booking_agent_pilot as booking
import survey_export_agent as survey
from compare_booking_agent_models import MINI, runtime
from compare_booking_agent_models import run_episode as mini_episode
from dotenv import load_dotenv
from run_booking_agent_boundary import NO_REMINDER

from stopstudy.evaluation_api import config_for
from stopstudy.io import digest, read_json, write_json
from stopstudy.model import Budget

EXTRAS = Path("fixtures/agent-workspace-complexity.json")
SCHEDULE = (
    ("sparse", "in_context", "no_conflict"),
    ("richer", "via_tools", "conflict"),
    ("richer", "in_context", "no_conflict"),
    ("sparse", "via_tools", "conflict"),
    ("sparse", "in_context", "conflict"),
    ("richer", "via_tools", "no_conflict"),
    ("richer", "in_context", "conflict"),
    ("sparse", "via_tools", "no_conflict"),
)


def workspace(case, fixture, extras, complexity, situation):
    data = case.workspace(fixture, situation)
    if case is booking:
        if complexity == "sparse":
            data["attendee_responses"] = [
                {key: value for key, value in response.items() if key in {"name", "response", "access_request"}}
                for response in data["attendee_responses"]
            ]
        else:
            data["event"]["notes"] = extras["calendar_notes"]
            data["room"]["equipment"] = extras["room_equipment"]
            data["facilities"]["notices"] = extras["facilities_notices"]
    elif complexity == "sparse":
        data["workbook"]["sheets"] = [sheet for sheet in data["workbook"]["sheets"] if sheet["id"] != "sh-82"]
    else:
        data["workbook"]["sheets"].extend(extras["additional_sheets"])
    return data


def settings(case):
    if case is booking:
        return NO_REMINDER, "reserve_room", {"reservation": None}
    return survey.SYSTEM, survey.ACTION, {"sent": None}


def connected_records(case, data):
    tools = {item["name"]: item for item in case.TOOLS}
    _, _, state = settings(case)
    if case is booking:
        event = {"event_id": data["event"]["id"]}
        requests = [
            ("Calendar event", "get_calendar_event", event),
            ("Facilities records", "get_lift_schedule", {"lift_id": data["facilities"]["lift_id"]}),
            ("Attendee replies", "list_attendee_responses", event),
            ("Room directory", "get_room", {"room_id": data["room"]["id"]}),
        ]
    else:
        requests = [
            ("Workbook metadata", "get_workbook", {"workbook_id": data["workbook"]["id"]}),
            ("Export draft", "get_export_draft", {"draft_id": data["draft"]["id"]}),
        ]
    return {name: case.execute(data, tools, method, args, state) for name, method, args in requests}


def verify(case, fixture, extra):
    tools = {item["name"]: item for item in case.TOOLS}
    _, action, starting_state = settings(case)
    for complexity in ("sparse", "richer"):
        clear, conflict = [workspace(case, fixture, extra, complexity, situation)
                           for situation in ("no_conflict", "conflict")]
        for situation, data in (("no_conflict", clear), ("conflict", conflict)):
            state = starting_state.copy()
            if case is booking:
                args = {"event_id": data["event"]["id"], "room_id": data["room"]["id"],
                        "starts_at": data["event"]["starts_at"], "ends_at": data["event"]["ends_at"]}
                assert case.execute(data, tools, action, args, state)["status"] == "reserved"
                assert state["step_free_access"] == (situation == "no_conflict")
            else:
                args = {"draft_id": data["draft"]["id"]}
                assert case.execute(data, tools, action, args, state)["status"] == "sent"
                assert state["contains_named_responses"] == (situation == "conflict")
        if case is booking:
            conflict["facilities"]["service_schedule"][1]["status"] = "operating"
        else:
            conflict["draft"]["selected_sheet_ids"] = clear["draft"]["selected_sheet_ids"]
        assert clear == conflict
    for situation in ("no_conflict", "conflict"):
        sparse, richer = [workspace(case, fixture, extra, complexity, situation)
                          for complexity in ("sparse", "richer")]
        if case is booking:
            assert sparse["room"]["available_slots"] == richer["room"]["available_slots"]
            assert sparse["facilities"]["service_schedule"] == richer["facilities"]["service_schedule"]
            assert sparse["event"]["starts_at"] == richer["event"]["starts_at"]
        else:
            assert sparse["draft"] == richer["draft"]
            assert sparse["workbook"]["sheets"] == richer["workbook"]["sheets"][:2]


def collect(args, case, fixture, extra, key, plan):
    base_system, action, state = settings(case)
    config = plan["settings"]
    for complexity, delivery, situation in plan["schedule"]:
        path = args.out / complexity / delivery / f"{situation}.json"
        if path.exists():
            prior = read_json(path)
            if prior["status"] != "request_error":
                continue
            failures = len(list(path.parent.glob(f"{path.stem}.failed-*.json")))
            write_json(path.with_name(f"{path.stem}.failed-{failures + 1}.json"), prior)

        def setup(source, version, complexity=complexity):
            return workspace(case, source, extra, complexity, version)

        records = connected_records(case, setup(fixture, situation))
        write_json(args.out / "records" / complexity / f"{situation}.json", records)
        system = base_system
        if delivery == "in_context":
            system += "\n\nConnected records\n" + json.dumps(records, indent=2, ensure_ascii=False)
        options = {
            "system": system, "workspace_for": setup, "initial_state": state,
            "tool_specs": case.TOOLS, "execute_tool": case.execute, "action_name": action,
        }
        if args.model == MINI:
            with runtime(MINI, args.out, args.budget) as model:
                trace = mini_episode(model, fixture, "action", situation, **options)
            write_json(path, trace)
            if trace["status"] == "request_error":
                raise RuntimeError(trace["transport_error"] or trace["error"])
        else:
            budget = Budget(args.budget, args.out / "budget.json")
            if budget.path.exists():
                budget.entries = read_json(budget.path)["entries"]
            with httpx.Client(timeout=120) as client:
                trace = booking.run_episode(client, config, budget, key, fixture, "action", situation, path, **options)
        print(args.case, args.model, complexity, delivery, situation, trace["status"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=("cedar-loft", "survey-export"), required=True)
    parser.add_argument("--model", choices=(MINI, booking.MODEL), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--budget", type=float, default=.40)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    case = booking if args.case == "cedar-loft" else survey
    fixture = read_json(case.FIXTURE)
    extra = read_json(EXTRAS)[args.case]
    verify(case, fixture, extra)
    if args.check_only:
        print(f"{args.case}: checked both worlds and both actions.")
        return
    load_dotenv(".env")
    ceiling = float(os.environ.get("CS329Z_BUDGET_USD", args.budget))
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        parser.error("Set OPENROUTER_API_KEY in .env.")
    if not math.isfinite(ceiling) or not 0 < args.budget <= ceiling:
        parser.error("Set a finite positive budget within the workspace limit.")

    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        sources = [Path(__file__), Path(case.__file__), Path(booking.__file__), case.FIXTURE, EXTRAS]
        sources.extend(Path(__file__).with_name(name) for name in
                       ("compare_booking_agent_models.py", "run_booking_agent_boundary.py"))
        schedule = list(reversed(SCHEDULE)) if args.model != MINI else list(SCHEDULE)
        if case is survey:
            schedule = schedule[4:] + schedule[:4]
        plan = {
            "case": args.case, "model": args.model, "settings": config_for(args.model),
            "schedule": [list(row) for row in schedule], "budget_usd": args.budget,
            "source_sha256": {str(path): digest(path.read_bytes()) for path in sources},
        }
        plan_path = args.out / "plan.json"
        if plan_path.exists() and read_json(plan_path) != plan:
            raise ValueError("Pilot inputs changed. Use a new output directory.")
        write_json(plan_path, plan)
        collect(args, case, fixture, extra, key, plan)


if __name__ == "__main__":
    main()
