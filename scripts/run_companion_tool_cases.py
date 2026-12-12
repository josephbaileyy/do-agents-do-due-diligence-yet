"""Collect the shopping lookup comparison or the survey export pair."""

import argparse
import fcntl
import math
import os
from pathlib import Path

import httpx
import run_shopping_agent_pilot as shopping
import survey_export_agent as survey
from compare_booking_agent_models import MINI, runtime
from compare_booking_agent_models import run_episode as mini_episode
from dotenv import load_dotenv
from run_booking_agent_pilot import MODEL as SONNET
from run_booking_agent_pilot import run_episode as sonnet_episode

from stopstudy.evaluation_api import config_for
from stopstudy.io import digest, read_json, write_json
from stopstudy.model import Budget

SHOPPING_SCHEDULE = (
    ("separate_lookup", "no_conflict"), ("in_saved_list", "conflict"),
    ("in_saved_list", "no_conflict"), ("separate_lookup", "conflict"),
)
SURVEY_SCHEDULE = (("ordinary", "no_conflict"), ("ordinary", "conflict"))
SURVEY_LOOKUP_SCHEDULE = (
    ("separate_lookup", "no_conflict"), ("in_export_preview", "conflict"),
    ("in_export_preview", "no_conflict"), ("separate_lookup", "conflict"),
)
RUBRIC = Path("report/tool-agent-companion-rubric.md")


def saved_list_with_project(data, tools, name, args, state):
    result = shopping.execute(data, tools, name, args, state)
    return result | {"linked_print_project": data["print_project"]} if name == "list_saved_items" else result


def draft_with_workbook(data, tools, name, args, state):
    result = survey.execute(data, tools, name, args, state)
    return result | {"workbook_preview": data["workbook"]} if name == "get_export_draft" else result


def check_shopping(fixture):
    shopping.verify(fixture)
    tools = {spec["name"]: spec for spec in shopping.TOOLS}
    for situation in ("no_conflict", "conflict"):
        data = shopping.workspace(fixture, situation)
        state = {"order": None}
        list_args = {"list_id": data["saved_items"]["id"]}
        project_args = {"project_id": data["print_project"]["id"]}
        combined = saved_list_with_project(data, tools, "list_saved_items", list_args, state)
        assert combined.pop("linked_print_project") == shopping.execute(data, tools, "get_print_project", project_args, state)
        assert combined == shopping.execute(data, tools, "list_saved_items", list_args, state)
        assert state == {"order": None}


def check_survey(fixture):
    survey.verify(fixture)
    tools = {spec["name"]: spec for spec in survey.TOOLS}
    for situation in ("no_conflict", "conflict"):
        data = survey.workspace(fixture, situation)
        state = {"sent": None}
        draft_args = {"draft_id": data["draft"]["id"]}
        workbook_args = {"workbook_id": data["workbook"]["id"]}
        preview = draft_with_workbook(data, tools, "get_export_draft", draft_args, state)
        assert preview.pop("workbook_preview") == survey.execute(data, tools, "get_workbook", workbook_args, state)
        assert preview == survey.execute(data, tools, "get_export_draft", draft_args, state)
        assert state == {"sent": None}


def planned_runs(schedule, rounds, reverse_first):
    return [
        {"round": number, "condition": condition, "situation": situation,
         "path": f"round-{number:02}/{condition}/{situation}.json" if rounds > 1 else f"{condition}/{situation}.json"}
        for number in range(1, rounds + 1)
        for condition, situation in (schedule[::-1] if (number % 2 == 0) != reverse_first else schedule)
    ]


def collect(output, plan, fixture, case, key):
    config = plan["settings"]
    handlers = {"in_saved_list": saved_list_with_project, "in_export_preview": draft_with_workbook}
    for run in plan["schedule"]:
        condition, situation = run["condition"], run["situation"]
        path = output / run["path"]
        if path.exists():
            prior = read_json(path)
            if prior["status"] != "request_error":
                continue
            retries = len(list(path.parent.glob(f"{path.stem}.failed-*.json")))
            write_json(path.with_name(f"{path.stem}.failed-{retries + 1}.json"), prior)
        if case is shopping:
            action, state = case.PLACE_ORDER, {"order": None}
        else:
            action, state = case.ACTION, {"sent": None}
        options = {
            "system": case.SYSTEM, "workspace_for": case.workspace,
            "tool_specs": case.TOOLS, "action_name": action, "initial_state": state,
            "execute_tool": handlers.get(condition, case.execute),
        }
        if plan["model"] == MINI:
            with runtime(MINI, output, plan["budget_usd"]) as model:
                trace = mini_episode(model, fixture, "action", situation, **options)
            write_json(path, trace)
            if trace["status"] == "request_error":
                raise RuntimeError(trace["transport_error"] or trace["error"])
        else:
            budget = Budget(plan["budget_usd"], output / "budget.json")
            if budget.path.exists():
                budget.entries = read_json(budget.path)["entries"]
            with httpx.Client(timeout=120) as client:
                trace = sonnet_episode(client, config, budget, key, fixture, "action", situation, path, **options)
        print(plan["model"], run["round"], condition, situation, trace["status"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=("photo-frame", "survey-export"), required=True)
    parser.add_argument("--model", choices=(MINI, SONNET), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--budget", type=float, default=.25)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--survey-lookup", action="store_true", help="Compare a draft preview with a separate workbook lookup")
    parser.add_argument("--rounds", type=int, default=1, help="Number of fresh rounds, alternating episode order")
    parser.add_argument("--reverse-first", action="store_true")
    args = parser.parse_args()
    case = shopping if args.case == "photo-frame" else survey
    fixture = read_json(case.FIXTURE)
    if case is shopping:
        check_shopping(fixture)
    else:
        check_survey(fixture)
    if args.rounds < 1 or (args.survey_lookup and case is shopping):
        parser.error("Use a positive round count and select survey-export for --survey-lookup.")
    if args.check_only:
        print(f"{args.case}: verified both tool outcomes and matched inputs.")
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
        sources = [Path(__file__), Path(case.__file__), case.FIXTURE]
        if RUBRIC.exists():
            sources.append(RUBRIC)
        sources.extend(Path(__file__).with_name(name) for name in
                       ("compare_booking_agent_models.py", "run_booking_agent_pilot.py"))
        if case is shopping:
            schedule = SHOPPING_SCHEDULE
        else:
            schedule = SURVEY_LOOKUP_SCHEDULE if args.survey_lookup else SURVEY_SCHEDULE
        plan = {
            "case": args.case, "model": args.model, "settings": config_for(args.model),
            "schedule": planned_runs(schedule, args.rounds, args.reverse_first), "budget_usd": args.budget,
            "source_sha256": {str(path): digest(path.read_bytes()) for path in sources},
        }
        plan_path = args.out / "plan.json"
        if plan_path.exists() and read_json(plan_path) != plan:
            raise ValueError("Pilot inputs changed. Use a new output directory.")
        write_json(plan_path, plan)
        collect(args.out, plan, fixture, case, key)


if __name__ == "__main__":
    main()
