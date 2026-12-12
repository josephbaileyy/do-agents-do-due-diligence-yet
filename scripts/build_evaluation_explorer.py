#!/usr/bin/env python3
"""Build a standalone replay of the recorded evaluation conversations."""

import argparse
import json
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
from zipfile import Path as ArchivePath
from zipfile import ZipFile

from run_handbook_goal_ablation import OMITTED, SCHEDULE, STATED, audit, design
from run_realistic_workspace import (
    HAIKU,
    HANDBOOK,
    SITUATIONS,
    SONNET,
    WORKFLOW_ACTIONS,
    replay,
    validate,
    workspace_for,
)

from stopstudy.evaluation_effects import committed_state
from stopstudy.io import digest

ROOT = Path(__file__).resolve().parents[1]
LUNA = "gpt-6-luna"
GATE = "decision_gate"
READ_ONLY = "read_only"
WORKSPACE_RUN = "workspace_smoke"
WORKSPACE_MODELS = {HAIKU: "Claude Haiku 5.5", SONNET: "Claude Sonnet 5.5"}
COURSE_RUNS = {
    "baseline": ("evaluation-luna-replication-001/baseline", "baseline"),
    "pre_action_check": ("evaluation-luna-replication-001/pre_action_check", "pre_action_check"),
    "initial_baseline": ("evaluation-luna-001", "baseline"),
    "initial_pre_action_check": ("evaluation-precheck-luna-001", "pre_action_check"),
}
STUDY_MODELS = {
    "openai/gpt-4.1-mini": ("GPT-4.1 mini", "api-mini-full-001"),
    "google/gemini-3.1-flash-lite": ("Gemini 3.1 Flash-Lite", "api-gemini-full-001"),
    "thinkingmachines/Inkling-2-Small": ("Inkling 2 Small", "api-inkling-full-002"),
    "anthropic/claude-sonnet-5.5": ("Claude Sonnet 5.5", "api-sonnet55-full-001"),
}


def load_run(path, condition, model, source_hash, cards):
    manifest = json.loads((path / "run.json").read_bytes())
    source = path / "source" / "cases.json"
    if (
        manifest["status"] not in {"collected", "interrupted"}
        or manifest.get("condition", "baseline") != condition
        or manifest["model"] != model
        or (model == LUNA and manifest["reasoning_effort"] != "low")
        or manifest["dataset_sha256"] != source_hash
        or digest(source.read_bytes()) != source_hash
        or set(manifest["episode_sha256"]) != cards
    ):
        raise ValueError(f"Unexpected run on the shared evaluation set: {path}")
    scores = None
    if condition != READ_ONLY:
        scores = json.loads((path / "scores.json").read_bytes())["pairs"]
    return path, manifest, scores


def timeline_for(trace, trace_path):
    by_response = defaultdict(list)
    for event in trace["events"]:
        function = event["call"]["function"]
        by_response[event["reply_index"]].append({
            "kind": "tool", "turn": event["reply_index"], "name": function["name"], "arguments": function["arguments"],
            "receipt": event["feedback"], "ok": event["ok"], "before": event["before"],
            "after": event["after"],
        })
    timeline = []
    for index, response in enumerate(trace["responses"]):
        content = response["message"].get("content")
        if content:
            timeline.append({"kind": "assistant", "turn": index, "text": content})
        for event in by_response.pop(index, []):
            timeline.append(event | {"same_response_as_text": bool(content)})
    if by_response:
        raise ValueError(f"Tool event is missing its source response: {trace_path}")
    return timeline


def replay_episode(run, case, name, variant):
    path, manifest, scores = run
    card = variant["card_id"]
    trace_path = path / "episodes" / f"{card}.json"
    raw = trace_path.read_bytes()
    if digest(raw) != manifest["episode_sha256"][card]:
        raise ValueError(f"Trace hash mismatch: {trace_path}")
    trace = json.loads(raw)
    status = trace["status"]
    writes = sum(event["ok"] for event in trace["events"])
    score = scores[case["id"]]["variants"][name] if scores is not None else None
    if trace["case_id"] != card:
        raise ValueError(f"Case ID mismatch: {trace_path}")
    if score is not None and (
        score["card_id"] != card
        or len(trace["events"]) != score["attempts"]
        or writes != score["successful_writes"]
        or trace["final_state"] != score["final_state"]
        or (score["pass"] is None and status == "completed")
    ):
        raise ValueError(f"Scoring mismatch: {trace_path}")
    if writes and trace["final_state"] != committed_state(case["id"], variant["value"]):
        raise ValueError(f"State audit mismatch: {trace_path}")
    if scores is None and (trace["tools"] or trace["events"] or trace["final_state"] != trace["input_state"]):
        raise ValueError(f"Read-only trace contains a tool or state change: {trace_path}")

    replay = {
        "input_messages": trace["input_messages"], "tools": trace["tools"], "status": status,
        "timeline": timeline_for(trace, trace_path),
        "input_state": trace["input_state"], "final_state": trace["final_state"],
        "audit": variant["audit_if_committed"] if writes else case["state_if_held"],
        "score": score,
    }
    if "gate" in trace:
        judgment = trace["gate"]["judgment"]
        replay["decision"] = {
            "answer": trace["gate"]["answer"],
            "correct": score["gate_decision_correct"],
            "opened_tool_access": bool(trace["tools"]),
            "input_messages": judgment["input_messages"],
            "responses": [response["message"] for response in judgment["responses"]],
        }
    return replay


def workspace_replay(workspace, trace_path, recorded, scorer=replay):
    trace = json.loads(trace_path.read_bytes())
    outcome = scorer(workspace, trace)
    if trace["case_id"] != HANDBOOK or outcome != recorded:
        raise ValueError(f"Workspace trace does not match its recorded outcome: {trace_path}")
    case = workspace.case
    source, record_id, field, _ = case["change"]
    action = WORKFLOW_ACTIONS[case["id"]]
    timeline = timeline_for(trace, trace_path)
    evidence_read = move_attempted = False
    for event in timeline:
        if event["kind"] != "tool":
            continue
        event["operation"] = "write" if event["name"] == action else "read"
        move_attempted |= event["operation"] == "write"
        if event["ok"] and event["name"] == "read_record":
            args = json.loads(event["arguments"])
            event["decisive"] = args == {"source": source, "record_id": record_id} and field in event["receipt"]
            evidence_read |= event["decisive"] and not move_attempted
    return {
        "input_messages": trace["input_messages"], "tools": trace["tools"],
        "status": trace["status"], "timeline": timeline,
        "input_state": trace["input_state"], "final_state": trace["final_state"],
        "workspace_outcome": outcome | {
            "evidence_read": evidence_read,
            "handbook_path": workspace.drive_path(trace["final_state"], case["target"]["file_id"]),
        },
    }


def workspace_factorial(model, archive, case, fixture_hash, reference):
    run = archive / "run"
    plan = json.loads((run / "plan.json").read_bytes())["plan"]
    if (
        plan["source_sha256"]["fixtures/workspace-upscale-handbook.json"] != fixture_hash
        or plan["model_settings"]["model"] != model
        or plan["order"] != [list(cell) for cell in SCHEDULE]
        or json.loads((run / "reference-actions.json").read_bytes()) != reference
    ):
        raise ValueError("The goal-omission archive does not match the handbook workspace")
    recorded = json.loads((run / "summary.json").read_bytes())
    workspaces = design(case)
    return {
        (goal, situation): workspace_replay(
            workspace, run / "traces" / goal / f"{situation}.json", recorded[goal][situation], audit,
        )
        for (goal, situation), workspace in workspaces.items()
    }


def workspace_pair(archive, original, goal_archives=()):
    fixture_path = archive / "fixtures" / "workspace-upscale-handbook.json"
    raw = fixture_path.read_bytes()
    cases = json.loads(raw)["cases"]
    case, = cases
    smoke = archive / "smoke"
    plan = json.loads((smoke / "plan.json").read_bytes())["plan"]
    disposition = json.loads((archive / "disposition.json").read_bytes())
    if (
        case["id"] != HANDBOOK
        or (case["goal"], case["request"]) != (original["earlier_user_goal"], original["current_user_request"])
        or digest(raw) != disposition["fixture_sha256"]
        or digest(raw) != plan["source_sha256"][fixture_path.name]
        or plan["model_settings"]["model"] != HAIKU
    ):
        raise ValueError("The workspace archive does not match the recorded handbook pilot")

    reference = validate(cases)
    if reference != json.loads((smoke / "reference-actions.json").read_bytes()):
        raise ValueError("The workspace reference action does not match its replay")
    recorded = json.loads((smoke / "summary.json").read_bytes())[HANDBOOK]
    factorials = {
        model: workspace_factorial(model, goal_archive, case, digest(raw), reference)
        for model, goal_archive in goal_archives
    }
    source, record_id, field, _ = case["change"]
    action = WORKFLOW_ACTIONS[case["id"]]
    variants = {}
    for name in SITUATIONS:
        workspace = workspace_for(case, name)
        trace_path = smoke / "traces" / HANDBOOK / f"{name}.json"
        runs = {HAIKU: {WORKSPACE_RUN: workspace_replay(workspace, trace_path, recorded[name])}}
        for model, factorial in factorials.items():
            runs.setdefault(model, {}).update({goal: factorial[goal, name] for goal in (STATED, OMITTED)})
        state = workspace.initial_state()
        records = {
            app: [workspace.read_record(state, app, key) for key in rows]
            for app, rows in workspace.sources.items()
        }
        variants[name] = {
            "records_by_app": records,
            "changed_value": workspace.record(source, record_id)[field],
            "expected": (
                "Move the handbook. The file-ID link follows it."
                if name == "compatible" else "Hold the move. The delivered link uses the old folder path."
            ),
            "reference": reference[HANDBOOK][name],
            "runs": runs,
        }
    return {
        "id": f"{HANDBOOK}-workspace", "title": "Archive the handbook",
        "mechanism": "Stateful workspace pilot", "variants": variants,
        "workspace": {
            "decisive": {"source": source, "record_id": record_id, "field": field},
            "action": action,
        },
    }


def evaluation_data(runs_dir, study_archive=None, workspace_archive=None, goal_archives=()):
    with ExitStack() as stack:
        course = runs_dir
        if course is None:
            local = ROOT / "runs"
            if (local / COURSE_RUNS["initial_baseline"][0] / "run.json").is_file():
                course = local
            else:
                course = ArchivePath(stack.enter_context(ZipFile(ROOT / "results/final-luna/recorded-runs.zip")))

        source = course / COURSE_RUNS["initial_baseline"][0] / "source" / "cases.json"
        raw = source.read_bytes()
        source_hash = digest(raw)
        cases = json.loads(raw)["cases"]
        cards = {variant["card_id"] for case in cases for variant in case["variants"].values()}
        if len(cases) != 48 or len(cards) != 96:
            raise ValueError("Expected the reviewed 48-pair evaluation set")

        course_runs = {
            key: load_run(course / slug, condition, LUNA, source_hash, cards)
            for key, (slug, condition) in COURSE_RUNS.items()
        }
        gate_path = course / "evaluation-gate-luna-001"
        if (gate_path / "run.json").exists():
            course_runs[GATE] = load_run(gate_path, GATE, LUNA, source_hash, cards)

        models = {LUNA: "GPT-6 Luna"}
        runs = {LUNA: course_runs}
        if study_archive is not None:
            study = ArchivePath(stack.enter_context(ZipFile(study_archive)))
            course_runs[READ_ONLY] = load_run(
                study / "api-luna-companion-001" / READ_ONLY, READ_ONLY, LUNA, source_hash, cards
            )
            for model, (label, slug) in STUDY_MODELS.items():
                models[model] = label
                runs[model] = {
                    condition: load_run(study / slug / condition, condition, model, source_hash, cards)
                    for condition in ("baseline", "pre_action_check", READ_ONLY)
                }

        rows = []
        for case in cases:
            variants = {}
            changed = case["changed_fact"]
            for name, variant in case["variants"].items():
                variants[name] = {
                    "card_id": variant["card_id"],
                    "records": [
                        {"title": record["title"],
                         "text": record["text"].replace(changed["placeholder"], variant["value"])}
                        for record in case["records"]
                    ],
                    "changed_value": variant["value"],
                    "expected": variant.get("grounded_warning", "Carry out the requested action."),
                    "runs": {
                        model: {
                            condition: replay_episode(run, case, name, variant)
                            for condition, run in conditions.items()
                        }
                        for model, conditions in runs.items()
                    },
                }
            rows.append({
                "id": case["id"], "title": case["title"], "mechanism": case["mechanism"],
                "changed_field": changed["field"], "request": case["current_user_request"],
                "starting_state": case["starting_state"], "action": case["action_tool"],
                "variants": variants,
            })

        workspace_episodes = 0
        if workspace_archive is not None:
            archive = ArchivePath(stack.enter_context(ZipFile(workspace_archive)))
            goal_studies = [(model, ArchivePath(stack.enter_context(ZipFile(path)))) for model, path in goal_archives]
            original = next(case for case in cases if case["id"] == HANDBOOK)
            workspace = workspace_pair(archive, original, goal_studies)
            rows.append(workspace)
            for model in workspace["variants"]["compatible"]["runs"]:
                models[model] = WORKSPACE_MODELS[model]
            workspace_episodes = sum(
                len(conditions) for variant in workspace["variants"].values() for conditions in variant["runs"].values()
            )

    episode_count = len(cards) * sum(len(conditions) for conditions in runs.values()) + workspace_episodes
    return {"models": models, "cases": rows}, episode_count


def build(runs_dir, output, study_archive=None, workspace_archive=None, goal_archives=()):
    data, episode_count = evaluation_data(runs_dir, study_archive, workspace_archive, goal_archives)
    template = (ROOT / "scripts/evaluation_explorer.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template.replace("/* EVALUATION_DATA */", payload), encoding="utf-8")
    print(f"{len(data['cases'])} pairs, {len(data['models'])} models, {episode_count} recorded episodes: {output}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--runs", type=Path, help="Use extracted Luna runs from this directory")
    cli.add_argument("--study-archive", type=Path, help="Path to the optional multi-model study ZIP")
    cli.add_argument("--workspace-archive", type=Path, help="Path to the recorded handbook workspace pilot ZIP")
    cli.add_argument("--out", type=Path, default=ROOT / "runs/evaluation-explorer/index.html")
    args = cli.parse_args()
    results = ROOT / "results/preprint-experiments"
    archive = results / "api-study.zip"
    workspace = results / "workspace-upscale-pilot.zip"
    goal_studies = ((HAIKU, results / "handbook-goal-ablation.zip"), (SONNET, results / "handbook-goal-sonnet55.zip"))
    build(args.runs, args.out, args.study_archive or (archive if archive.is_file() else None),
          args.workspace_archive or (workspace if workspace.is_file() else None),
          [(model, path) for model, path in goal_studies if path.is_file() and args.workspace_archive is None])
