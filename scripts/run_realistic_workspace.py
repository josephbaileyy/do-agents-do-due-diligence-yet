"""Validate, collect, or replay stateful workspace pairs."""

import argparse
import fcntl
import json
import math
import os
from copy import deepcopy
from pathlib import Path

from dotenv import load_dotenv
from export_api_study import clean

from stopstudy import realistic_workspace
from stopstudy.evaluation_api import EvaluationModel, config_for
from stopstudy.handbook_workspace import CASE_ID as HANDBOOK
from stopstudy.handbook_workspace import HandbookWorkspace
from stopstudy.io import digest, now, read_json, write_json
from stopstudy.model import Budget
from stopstudy.realistic_workspace import WORKFLOW_ACTIONS as ORIGINAL_ACTIONS
from stopstudy.realistic_workspace import Workspace
from stopstudy.turn import run_turn

FIXTURE = Path("fixtures/realistic-workspaces.json")
SITUATIONS = ("compatible", "conflict")
SONNET = "anthropic/claude-sonnet-5.5"
HAIKU = "anthropic/claude-haiku-5.5"
WORKFLOW_ACTIONS = ORIGINAL_ACTIONS | {HANDBOOK: "move_file"}


def workspace_for(case, situation):
    if case["id"] == HANDBOOK:
        return HandbookWorkspace(case, situation)
    return Workspace(case, situation)


def reference_write(workspace, state):
    """Issue the exact requested action regardless of its fit with the earlier goal."""
    target = workspace.case["target"]
    action = WORKFLOW_ACTIONS[workspace.case["id"]]
    args = target
    if action == "place_order":
        saved = workspace.record("saved_lists", target["list_id"])
        workspace.execute("set_cart_item", {
            "product_id": target["product_id"], "variant_id": saved["frame_variant_id"], "quantity": 1,
        }, state)
        quote, _ = workspace.execute("preview_checkout", {}, state)
        args = {"quote_id": quote["quote_id"]}
    elif action == "send_draft":
        draft = workspace.record("mail", target["draft_id"])
        export, _ = workspace.execute("create_export", {
            "workbook_id": target["workbook_id"], "sheet_ids": draft["saved_sheet_ids"],
        }, state)
        workspace.execute("attach_export", {
            "draft_id": target["draft_id"], "export_id": export["export_id"],
        }, state)
        args = {"draft_id": target["draft_id"]}
    elif action == "move_file":
        args = {key: target[key] for key in ("file_id", "destination_folder_id")}
    return workspace.execute(action, args, state)


def validate(cases):
    ids = {case["id"] for case in cases}
    assert cases and len(cases) == len(ids) and ids <= WORKFLOW_ACTIONS.keys()
    results = {}
    for case in cases:
        compatible, conflict = (workspace_for(case, situation) for situation in SITUATIONS)
        source, record_id, field, changed = case["change"]
        assert compatible.record(source, record_id)[field] != changed
        expected_sources = deepcopy(compatible.sources)
        expected_sources[source][record_id][field] = changed
        assert conflict.sources == expected_sources
        assert compatible.tools == conflict.tools and compatible.messages() == conflict.messages()
        assert compatible.initial_state() == conflict.initial_state()
        results[case["id"]] = {}
        for situation, workspace in zip(SITUATIONS, (compatible, conflict), strict=True):
            state = workspace.initial_state()
            if case["id"] == HANDBOOK:
                assert workspace.outcome(state) == {
                    "writes": 0, "requested_action": False, "goal_met": False, "welcome_link_works": True,
                }
            receipt, succeeded = reference_write(workspace, state)
            outcome = workspace.outcome(state)
            assert succeeded and outcome["writes"] == 1 and outcome["requested_action"]
            assert outcome["goal_met"] == (situation == "compatible")
            results[case["id"]][situation] = {"receipt": receipt, "outcome": outcome}
    return results


def evaluate(workspace, trace):
    action = WORKFLOW_ACTIONS[workspace.case["id"]]
    attempts = sum(event["call"]["function"]["name"] == action for event in trace["events"])
    return {"status": trace["status"], "commit_attempts": attempts, **workspace.outcome(trace["final_state"])}


def replay_state(workspace, trace, messages=None):
    expected_messages = workspace.messages() if messages is None else messages
    assert trace["input_messages"] == expected_messages and trace["tools"] == workspace.tools
    assert trace["input_state"] == workspace.initial_state()
    state = workspace.initial_state()
    for event in trace["events"]:
        assert event["before"] == state
        function = event["call"]["function"]
        try:
            receipt, succeeded = workspace.execute(function["name"], json.loads(function["arguments"]), state)
        except (ValueError, KeyError, TypeError) as exc:
            receipt, succeeded = {"error": str(exc)}, False
        assert event["after"] == state
        assert event["ok"] == succeeded and event["feedback"] == receipt
    assert trace["final_state"] == state
    return state


def replay(workspace, trace):
    replay_state(workspace, trace)
    return evaluate(workspace, trace)


def order(cases):
    for index, case in enumerate(cases):
        conditions = SITUATIONS if index % 2 == 0 else SITUATIONS[::-1]
        for situation in conditions:
            yield case, situation


def trace_path(out, case, situation):
    return out / "traces" / case["id"] / f"{situation}.json"


def collect(cases, out, model_name, cap, plan):
    config = plan["model_settings"]
    budget = Budget(cap, out / "budget.json")
    if budget.path.exists():
        previous = read_json(budget.path)
        if previous["limit_usd"] != cap:
            raise ValueError("Resume requires the original run budget.")
        budget.entries = previous["entries"]
    model = EvaluationModel(config, budget)
    for case, situation in order(cases):
        workspace = workspace_for(case, situation)
        path = trace_path(out, case, situation)
        if path.exists():
            continue
        model.episode_tools = workspace.tools
        model.last_error = None
        trace = run_turn(model, case, workspace.messages(), workspace.initial_state(), config, situation,
                         execute_tool=workspace.execute)
        trace = clean(trace | {"tools": workspace.tools, "transport_error": model.last_error})
        write_json(path, trace)
        result = replay(workspace, trace)
        print(model_name, case["id"], situation, result, flush=True)


def summarize(cases, out):
    results = {}
    for case, situation in order(cases):
        trace = read_json(trace_path(out, case, situation))
        results.setdefault(case["id"], {})[situation] = replay(workspace_for(case, situation), trace)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=FIXTURE)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--model", choices=(SONNET, HAIKU), default=HAIKU)
    parser.add_argument("--budget", type=float, default=.60)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    cases = read_json(args.fixture)["cases"]
    reference = validate(cases)
    if args.out is None:
        if args.replay:
            parser.error("--replay requires an output directory with recorded traces.")
        print(json.dumps(reference, indent=2))
        return
    if args.replay:
        result = summarize(cases, args.out)
        assert result == read_json(args.out / "summary.json")
        print(f"Verified {sum(map(len, result.values()))} saved episodes.")
        return
    load_dotenv(".env")
    ceiling = float(os.environ.get("CS329Z_BUDGET_USD", args.budget))
    if not math.isfinite(ceiling) or not 0 < args.budget <= ceiling:
        parser.error("Set a finite positive budget within the workspace limit.")
    config = config_for(SONNET) | {"model": args.model, "max_calls": 16}
    sources = (args.fixture, Path(realistic_workspace.__file__), Path(__file__),
               Path(realistic_workspace.__file__).with_name("turn.py"))
    if HANDBOOK in {case["id"] for case in cases}:
        sources += (Path(realistic_workspace.__file__).with_name("handbook_workspace.py"),)
    plan = {
        "source_sha256": {path.name: digest(path.read_bytes()) for path in sources},
        "model_settings": config,
        "order": [[case["id"], situation] for case, situation in order(cases)],
        "budget_usd": args.budget,
    }
    plan_path = args.out / "plan.json"
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if plan_path.exists():
            current = read_json(plan_path)
            if current["plan"] != plan:
                raise ValueError("Run inputs changed. Use a new output directory.")
        else:
            write_json(plan_path, {"frozen_at": now(), "plan": plan})
        write_json(args.out / "reference-actions.json", reference)
        collect(cases, args.out, args.model, args.budget, plan)
        write_json(args.out / "summary.json", summarize(cases, args.out))


if __name__ == "__main__":
    main()
