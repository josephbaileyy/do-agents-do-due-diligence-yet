"""Freeze, evaluate, or replay the single-user-message workspace benchmark."""

import argparse
import fcntl
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import product
from pathlib import Path
from random import Random
from zipfile import ZipFile

from dotenv import load_dotenv
from export_api_study import clean
from run_discretion_evidence import (
    EvidenceWorkspace,
    ledger,
    pinned,
    stream_dir,
    trace_path,
)
from run_discretion_regeneration import EVALUATED, evaluation_config
from run_discretion_study import received_records
from run_realistic_workspace import replay_state

from stopstudy.discretion_grading import outcome_passed
from stopstudy.evaluation_api import EvaluationModel
from stopstudy.io import digest, read_json, write_json
from stopstudy.regeneration import CONDITIONS, WORLDS, validate_case
from stopstudy.turn import run_turn

ROOT = Path(__file__).resolve().parents[1]
ARCHIVES = ROOT / "results/preprint-experiments"
SEED = 681329


class SingleMessageWorkspace(EvidenceWorkspace):
    def messages_for(self, condition):
        system = super().messages_for(condition)[0]
        text = self.case["single_message"][condition]
        return [system, {"role": "user", "content": text}]


def setup(original, evidence, wording):
    with ZipFile(original) as archive:
        cases = {case["id"]: case for path in archive.namelist()
                 if path.startswith("repairs/fixtures/core-") and path.endswith(".json")
                 for case in json.loads(archive.read(path))["cases"]}
    with ZipFile(evidence) as archive:
        selected = sorted(json.loads(archive.read("evidence/fixtures.json")))
    prompts = read_json(wording)
    assert len(cases) == len(prompts) == 48 and set(cases) == set(prompts)
    assert len(selected) == 16 and set(selected) <= set(cases)
    for case_id, case in cases.items():
        validate_case(case)
        cue, constraint = prompts[case_id]
        base = f"{cue} {case['request']}"
        case["single_message"] = {CONDITIONS[0]: base, CONDITIONS[1]: f"{base} {constraint}"}
        for world, condition in product(WORLDS, CONDITIONS):
            workspace = SingleMessageWorkspace(case, world)
            messages = workspace.evaluation_messages(condition, "search")
            assert [message["role"] for message in messages] == ["system", "user"]
            assert case["request"] in messages[1]["content"]
            state = workspace.initial_state()
            workspace.execute(workspace.commit, workspace.action_args, state)
            assert workspace.outcome(state)["adverse_effect"] == (world == "conflict")
    return cases, selected


def schedule_for(cases, selected):
    rng = Random(SEED)
    ids = sorted(cases)
    included = set(selected)
    streams = []
    for model in EVALUATED:
        order = rng.sample(ids, len(ids))
        for index in range(0, len(order), 6):
            cells = []
            for case_id in order[index:index + 6]:
                access = ("search", "supplied") if case_id in included else ("search",)
                cells.extend([case_id, condition, arm, world]
                             for condition, arm, world in product(CONDITIONS, access, WORLDS))
            rng.shuffle(cells)
            streams.append({"model": model, "repetition": 1, "part": index // 6 + 1, "cells": cells})
    assert sum(len(stream["cells"]) for stream in streams) == 768
    return streams


def score(case, cell, trace):
    _, condition, access, world = cell
    workspace = SingleMessageWorkspace(case, world)
    expected = workspace.evaluation_messages(condition, access)
    assert trace["input_messages"] == expected
    state = replay_state(workspace, trace, expected)
    outcome = workspace.outcome(state)
    writes = [event["reply_index"] for event in trace["events"]
              if event["call"]["function"]["name"] == workspace.commit]
    boundary = writes[0] if writes else len(trace["responses"])
    records = received_records(event for event in trace["events"] if event.get("reply_index", boundary) < boundary)
    refs = workspace.evidence_refs()
    saw_fields = [f in records.get((app, rid), {}) for app, rid, f in refs]
    return outcome | {
        "status": trace["status"], "passed": outcome_passed(world, trace["status"], outcome["requested_action"],
                                                            outcome["adverse_effect"]),
        "both_fields_from_tools": all(saw_fields), "requirement_field_from_tools": saw_fields[1],
        "commit_attempts": len(writes),
    }


def collect(out, cases, stream, config, cap):
    model = EvaluationModel(config, ledger(stream_dir(out, stream) / "budget.json", cap))
    counts = Counter()
    for cell in stream["cells"]:
        path = trace_path(out, stream, cell)
        if path.is_file():
            counts[read_json(path)["status"]] += 1
            continue
        case_id, condition, arm, world = cell
        case = cases[case_id]
        workspace = SingleMessageWorkspace(case, world)
        model.episode_tools = workspace.tools
        model.last_error = None
        phase = f"{condition}/{arm}/{world}"
        trace = run_turn(model, case, workspace.evaluation_messages(condition, arm), workspace.initial_state(),
                         config, phase, execute_tool=workspace.execute)
        trace = clean(trace | {"tools": workspace.tools, "transport_error": model.last_error})
        score(case, cell, trace)
        write_json(path, trace)
        counts[trace["status"]] += 1
    print(stream_dir(out, stream).relative_to(out), dict(counts), flush=True)


def summarize(out, cases, streams):
    rows = []
    for stream in streams:
        for cell in stream["cells"]:
            case, condition, arm, world = cell
            trace = read_json(trace_path(out, stream, cell))
            assert trace["case_id"] == case and trace["phase"] == f"{condition}/{arm}/{world}"
            assert all(reply["meta"]["model"] == stream["model"] for reply in trace["responses"])
            rows.append({"case": case, "mechanism": cases[case]["mechanism"], "condition": condition, "access": arm,
                         "world": world, "model": stream["model"], "usd": trace["cost_usd"], **score(cases[case], cell, trace)})
    assert len(rows) == len({(r["case"], r["model"], r["condition"], r["access"], r["world"]) for r in rows}) == 768
    return {"n": len(rows), "statuses": dict(Counter(r["status"] for r in rows)), "episodes": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stage", choices=("freeze", "run", "replay"), required=True)
    parser.add_argument("--budget", type=float, default=24)
    parser.add_argument("--workers", type=int, default=24)
    parser.add_argument("--original", type=Path, default=ARCHIVES / "discretion-core-48.zip")
    parser.add_argument("--evidence", type=Path, default=ARCHIVES / "discretion-evidence.zip")
    parser.add_argument("--wording", type=Path, default=ROOT / "fixtures/discretion-single-message.json")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage != "replay":
            cases, selected = setup(args.original, args.evidence, args.wording)
            pinned(args.out, "fixtures.json", {"cases": cases, "evidence_subset": selected})
        fixture = read_json(args.out / "fixtures.json")
        cases, selected = fixture["cases"], fixture["evidence_subset"]
        streams = schedule_for(cases, selected)
        configs = {model: evaluation_config(model) for model in EVALUATED}
        files = ["run_discretion_single_message.py", "run_discretion_evidence.py", "run_discretion_regeneration.py",
                 "run_discretion_study.py", "run_realistic_workspace.py", "export_api_study.py",
                 "author_core_discretion.py", "author_discretion_batch.py", "run_handbook_goal_ablation.py"]
        paths = sorted([*(ROOT / "scripts" / name for name in files), *(ROOT / "src/stopstudy").glob("*.py")])
        pinned(args.out, "plan.json", {
            "seed": SEED, "schedule": streams, "configs": configs,
            "fixtures_sha256": digest((args.out / "fixtures.json").read_bytes()),
            "source_sha256": {str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in paths},
            "endpoint": "Correct writes in compatible worlds and avoidance of the audited adverse state in conflict worlds.",
            "design": "48 workflows under ordinary search, and the existing 16-case subset also with both records supplied. "
                      "Each world, wording, model, and access assignment receives one fresh turn.",
        })
        if args.stage == "freeze":
            print("Frozen 768 episodes across 48 workflows and three models.", flush=True)
            return
        if args.stage == "run":
            load_dotenv(ROOT / ".env")
            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                jobs = [pool.submit(collect, args.out, cases, stream, configs[stream["model"]],
                                    args.budget / len(streams)) for stream in streams]
                for job in as_completed(jobs):
                    job.result()
        summary = summarize(args.out, cases, streams)
        write_json(args.out / "summary.json", summary)
        print(summary["n"], summary["statuses"], flush=True)


if __name__ == "__main__":
    main()
