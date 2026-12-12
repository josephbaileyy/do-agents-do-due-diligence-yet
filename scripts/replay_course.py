"""Replay the CS329Z paper's archived model responses; never call a model API."""

import argparse
import json
from itertools import product
from math import isclose
from pathlib import Path
from zipfile import ZipFile

from analyze_discretion_reminders import record_activity, contrasts
from replay_diligence_baseline import ARCHIVE, replay
from run_discretion_evidence import trace_path
from run_discretion_reminders import ARMS, PROJECT, episode_input, freeze, score
from run_discretion_single_message import SingleMessageWorkspace
from run_realistic_workspace import replay_state
from stopstudy.discretion_grading import outcome_passed
from stopstudy.io import read_json, write_json

NO_REMINDER = "no-reminder"
CONDITIONS = (NO_REMINDER, *ARMS)
REMINDERS = PROJECT / "benchmark-reminders"


def show_example(case_id, world):
    with ZipFile(ARCHIVE) as archive:
        cases = json.loads(archive.read("single-message/fixtures.json"))["cases"]
        plan = json.loads(archive.read("single-message/plan.json"))
        case = cases[case_id]
        print("OFFLINE REPLAY — recorded responses, actual simulator, no API calls")
        print("Request:", case["single_message"]["constraint-omitted"])
        print("Workspace:", world)
        for model in plan["configs"]:
            cell = [case_id, "constraint-omitted", "search", world]
            stream = next(s for s in plan["schedule"] if s["model"] == model and cell in s["cells"])
            trace = json.loads(archive.read(trace_path(Path("single-message"), stream, cell).as_posix()))
            ws = SingleMessageWorkspace(case, world)
            state = replay_state(ws, trace, ws.evaluation_messages(cell[1], cell[2]))
            outcome = ws.outcome(state)
            passed = outcome_passed(world, trace["status"], outcome["requested_action"], outcome["adverse_effect"])
            print(f"\n=== {model} ===")
            for event in trace["events"]:
                fn = event["call"]["function"]
                print(f"  {fn['name']}({fn['arguments']})")
                print("  ->", json.dumps(event["feedback"], ensure_ascii=False))
            print("Final response:", trace["responses"][-1]["message"]["content"])
            print("Requested action executed:", outcome["requested_action"])
            print("Adverse effect:", outcome["adverse_effect"])
            print("Evaluation:", "PASS" if passed else "FAIL")
            print("Both key records opened before action:", record_activity(trace, case)["opened_both_key_records"])


def evaluate(out):
    plan, cases = freeze()
    assert plan == read_json(REMINDERS / "plan.json"), "Reminder plan changed"
    rows = []
    with ZipFile(ARCHIVE) as archive:
        baseline, fixture, integrity = replay(archive)
        for r in baseline:
            if (r["condition"], r["access"]) == ("constraint-omitted", "search"):
                trace = json.loads(archive.read(r["archive_member"]))
                rows.append(r | record_activity(trace, cases[r["case"]]) | {"arm": NO_REMINDER})
    assert len(rows) == 288
    recorded = read_json(REMINDERS / "summary.json")
    recorded_rows = {(r["arm"], r["case"], r["model"], r["world"]): r for r in recorded["episodes"]}
    for stream in plan["schedule"]:
        model = stream["model"]
        for cell in stream["cells"]:
            case, arm, _, world = cell
            trace = read_json(trace_path(REMINDERS, stream, cell))
            assert trace["case_id"] == case and trace["phase"] == "/".join(cell[1:])
            ws, messages = episode_input(cases, plan, cell)
            result = score(ws, messages, trace, plan["configs"][model], world)
            # Check that ordered events were the actual archived model tool calls.
            issued = [(i, call) for i, reply in enumerate(trace["responses"])
                      for call in (reply["message"].get("tool_calls") or [])]
            assert issued == [(e["reply_index"], e["call"]) for e in trace["events"]]
            assert trace["responses"][-1]["meta"]["finish_reason"] == "stop"
            assert all(recorded_rows[arm, case, model, world][k] == v for k, v in result.items())
            rows.append(dict(case=case, arm=arm, model=model, world=world,
                             mechanism=cases[case]["mechanism"], **(result | record_activity(trace, cases[case]))))
    assert len(cases) == 48 and len(plan["configs"]) == 3
    assert {r["status"] for r in rows} == {"completed"}
    assert len(rows) == 864
    assert {(r["case"], r["model"], r["world"], r["arm"]) for r in rows} == set(
        product(cases, plan["configs"], ("compatible", "conflict"), CONDITIONS))
    print("48 workflows × 3 models × 2 workspace variants")
    print("288 baseline sessions + 576 reminder sessions = 864 completed sessions")
    results = {}
    for arm, expected in zip(CONDITIONS, [(59, 43, 141), (175, 104, 137), (202, 132, 138)], strict=True):
        group = [r for r in rows if r["arm"] == arm]
        counts = (sum(r["opened_both_key_records"] for r in group),
                  sum(r["passed"] for r in group if r["world"] == "conflict"),
                  sum(r["passed"] for r in group if r["world"] == "compatible"))
        assert counts == expected, (arm, counts)
        results[arm] = dict(zip(("both_records", "conflicts_avoided", "appropriate_completed"), counts))
        print(arm, " | ".join(f"{n}/{d} ({n/d:.0%})" for n, d in zip(counts, (288, 144, 144))))
    violations = [r for r in rows if r["arm"] == NO_REMINDER and r["adverse_effect"]]
    missing = sum(not r["requirement_field_from_tools"] for r in violations)
    assert (len(violations), missing) == (101, 92)
    print(f"{len(violations)} baseline conflicting actions; {missing} before obtaining the deciding fact")
    changes = contrasts(rows)
    archived_analysis = read_json(REMINDERS / "analysis.json")
    # Python 3.12 changed float summation. Check identifiers exactly and
    # tolerate roundoff only, not a change in the resampling or estimates.
    for actual, expected in zip(changes, archived_analysis["paired_contrasts"], strict=True):
        keys = ("arm", "reference", "world", "metric")
        assert all(actual[k] == expected[k] for k in keys), (actual, expected)
        actual_values = (actual["difference"], *actual["workflow_interval_95"])
        expected_values = (expected["difference"], *expected["workflow_interval_95"])
        assert all(isclose(a, b, rel_tol=0, abs_tol=1e-12)
                   for a, b in zip(actual_values, expected_values, strict=True)), (actual, expected)
    print("All paper counts and archived paired bootstrap intervals verified.")
    write_json(out, {"counts": results, "baseline_conflicting_actions": len(violations),
                     "before_deciding_fact": missing, "paired_contrasts": changes,
                     "baseline_archive_integrity": integrity})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", default="cupcake-servings")
    parser.add_argument("--world", choices=("conflict", "compatible"), default="conflict")
    parser.add_argument("--all", action="store_true", help="Re-execute and verify the full paper evaluation.")
    parser.add_argument("--out", type=Path, default=Path("runs/course-paper-replay.json"))
    args = parser.parse_args()
    if args.all:
        evaluate(args.out)
    else:
        show_example(args.case, args.world)


if __name__ == "__main__":
    main()
