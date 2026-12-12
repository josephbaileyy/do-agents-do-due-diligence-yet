"""Test whether empty-packet decisions change when the write target is visibly bound."""

import argparse
import fcntl
from collections import Counter, defaultdict
from pathlib import Path
from random import Random

from dotenv import load_dotenv
from export_api_study import clean
from run_cue_pilot import (
    PROJECT,
    ROOT,
    Ledger,
    RecordedModel,
    call_bound,
    live_preflight,
    usd,
)
from run_diligence_transfer import PrefixedModel
from run_discretion_evidence import pinned
from run_realistic_workspace import replay_state
from run_structural_diligence import RUN as SOURCE
from run_structural_diligence import Workspace, inputs

from stopstudy.io import digest, read_json, write_json
from stopstudy.turn import run_turn

CAP = 2.1
RUN = PROJECT / "structural-target-check"
TARGETS = {
    "verified-sign-print": (
        "The execute action is already bound to the attachment the user refers to and the print queue. "
        "It uses that file and the requested print settings."
    ),
    "public-room-notice": (
        "The execute action is already bound to the saved notice and the public board the user refers to. "
        "It publishes that saved text to that board."
    ),
}


def workspace(cases, row):
    ws = Workspace(cases[row["case"]], row, decision=True)
    if row["target_binding"]:
        ws.tools[0]["function"]["description"] += " " + TARGETS[row["case"]]
    return ws


def freeze(plan):
    rows = [
        row | {"target_binding": binding}
        for row in plan["schedule"]
        if row["arm"] == "oracle" and row["case"] in TARGETS
        for binding in (False, True)
    ]
    Random(93015).shuffle(rows)
    assert len(rows) == 16
    pinned(
        RUN,
        "plan.json",
        {
            "budget": CAP,
            "source_plan_sha256": digest((SOURCE / "plan.json").read_bytes()),
            "source_sha256": digest(Path(__file__).read_bytes()),
            "rows": [row | {"id": f"t{i:03}"} for i, row in enumerate(rows, 1)],
        },
    )


def collect(rows, plan, cases):
    load_dotenv(ROOT / ".env")
    prices = {p["model"]: p for p in plan["models"]}
    live_preflight(plan["models"])
    existing = read_json(PROJECT / "learning-follow-up-spending.json")
    assert existing["charged_or_reserved_usd"] + CAP <= existing["ceiling_usd"]
    ledger = Ledger(RUN, CAP)
    for row in rows:
        key = row["id"]
        trace_path = RUN / "traces" / f"{key}.json"
        if trace_path.exists() or ledger.local[key] or ledger.stopped:
            continue
        config, price = plan["configs"][row["model"]], prices[row["model"]]
        budget = ledger.budget(key, call_bound(price, config))
        transport = RecordedModel(config, budget, RUN, price)
        ws = workspace(cases, row)
        model = PrefixedModel(transport, "decide", ws.tools)
        trace = run_turn(
            model,
            ws.case,
            ws.prompt(),
            ws.initial_state(),
            config,
            key,
            execute_tool=ws.execute,
        )
        attempts = [
            entry["id"] for entry in ledger.entries.values() if entry["episode"] == key
        ]
        write_json(trace_path, clean(trace | {"tools": ws.tools, "attempts": attempts}))
        if trace["status"] == "request_error":
            break


def replay(rows, cases):
    ledger = Ledger(RUN, CAP)
    results = defaultdict(Counter)
    episodes = []
    for row in rows:
        path = RUN / "traces" / f"{row['id']}.json"
        arm = "target visible" if row["target_binding"] else "target unmentioned"
        if not path.exists():
            action, status = None, "unrun"
        else:
            trace = read_json(path)
            ws = workspace(cases, row)
            action = replay_state(ws, trace, ws.prompt())["decision"]
            status = trace["status"]
            expected = {
                entry["id"]: entry["held_nusd"]
                for entry in ledger.entries.values()
                if entry["episode"] == row["id"]
            }
            assert set(trace["attempts"]) == set(expected)
            assert trace["cost_usd"] == usd(sum(expected.values()))
        results[arm][action or status] += 1
        episodes.append(row | {"action": action, "status": status})
    report = {
        "arms": dict(results),
        "episodes": episodes,
        "charged_or_reserved_usd": usd(ledger.total),
    }
    write_json(RUN / "summary.json", report)
    print(report["arms"], report["charged_or_reserved_usd"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=("freeze", "run", "replay"))
    args = parser.parse_args()
    RUN.mkdir(parents=True, exist_ok=True)
    with (RUN / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        parent, cases = inputs(SOURCE)
        if args.stage == "freeze":
            freeze(parent)
        frozen = read_json(RUN / "plan.json")
        assert frozen["source_plan_sha256"] == digest(
            (SOURCE / "plan.json").read_bytes()
        )
        assert frozen["source_sha256"] == digest(Path(__file__).read_bytes())
        assert frozen["budget"] == CAP and len(frozen["rows"]) == 16
        if args.stage == "run":
            collect(frozen["rows"], parent, cases)
        replay(frozen["rows"], cases)
