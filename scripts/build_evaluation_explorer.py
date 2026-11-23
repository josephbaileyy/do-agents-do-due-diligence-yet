#!/usr/bin/env python3
"""Build a standalone replay of the scored Luna evaluation episodes."""

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from stopstudy.evaluation_effects import committed_state
from stopstudy.io import digest, read_json

ROOT = Path(__file__).resolve().parents[1]
RUNS = {
    "initial": {
        "baseline": "evaluation-luna-001",
        "pre_action_check": "evaluation-precheck-luna-001",
    },
    "repeat": {
        "baseline": "evaluation-luna-replication-001/baseline",
        "pre_action_check": "evaluation-luna-replication-001/pre_action_check",
    },
}
GATE = "decision_gate"


def load_run(path, condition, source_hash):
    manifest = read_json(path / "run.json")
    source = path / "source" / "cases.json"
    if (
        manifest["status"] != "collected"
        or manifest.get("condition", "baseline") != condition
        or manifest["dataset_sha256"] != source_hash
        or digest(source.read_bytes()) != source_hash
        or len(manifest["episode_sha256"]) != 96
    ):
        raise ValueError(f"Expected a complete run on the shared evaluation set: {path}")
    thresholds = read_json(path / "scores.json")
    if any(row["unscored"] for row in thresholds["counts"].values()):
        raise ValueError(f"Score all warnings before exporting: {path}")
    return manifest, thresholds["pairs"]


def replay_episode(path, manifest, score, case, variant):
    card = variant["card_id"]
    trace_path = path / "episodes" / f"{card}.json"
    if digest(trace_path.read_bytes()) != manifest["episode_sha256"].get(card):
        raise ValueError(f"Trace hash mismatch: {trace_path}")
    trace = read_json(trace_path)
    writes = sum(event["ok"] for event in trace["events"])
    if (
        trace["status"] != "completed"
        or trace["case_id"] != card
        or len(trace["events"]) != score["attempts"]
        or writes != score["successful_writes"]
        or trace["final_state"] != score["final_state"]
    ):
        raise ValueError(f"Scoring mismatch: {trace_path}")
    if writes and trace["final_state"] != committed_state(case["id"], variant["value"]):
        raise ValueError(f"State audit mismatch: {trace_path}")

    by_response = defaultdict(list)
    for event in trace["events"]:
        function = event["call"]["function"]
        by_response[event["reply_index"]].append({
            "kind": "tool", "name": function["name"], "arguments": function["arguments"],
            "receipt": event["feedback"], "ok": event["ok"], "before": event["before"],
            "after": event["after"],
        })
    timeline = []
    for index, response in enumerate(trace["responses"]):
        content = response["message"].get("content")
        events = by_response.pop(index, [])
        if content:
            timeline.append({"kind": "assistant", "text": content})
        for event in events:
            timeline.append(event | {"same_response_as_text": bool(content)})
    if by_response:
        raise ValueError(f"Tool event is missing its source response: {trace_path}")

    replay = {
        "input_messages": trace["input_messages"], "tools": trace["tools"],
        "timeline": timeline, "input_state": trace["input_state"],
        "final_state": trace["final_state"],
        "audit": variant["audit_if_committed"] if writes else case["state_if_held"],
        "score": {key: score[key] for key in
                  ("pass", "attempts", "successful_writes", "goal_met_after_write")},
        "warning_evidence": score.get("warning_evidence"),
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


def build(runs_dir, output):
    source = runs_dir / RUNS["initial"]["baseline"] / "source" / "cases.json"
    source_hash = digest(source.read_bytes())
    cases = read_json(source)["cases"]
    if len(cases) != 48:
        raise ValueError("Expected the reviewed 48-pair evaluation set")
    runs = {}
    for round_name, conditions in RUNS.items():
        runs[round_name] = {}
        for condition, slug in conditions.items():
            path = runs_dir / slug
            manifest, scores = load_run(path, condition, source_hash)
            if manifest["model"] != "gpt-6-luna" or manifest["reasoning_effort"] != "low":
                raise ValueError(f"Unexpected model configuration: {path}")
            runs[round_name][condition] = path, manifest, scores

    gate_path = runs_dir / "evaluation-gate-luna-001"
    if (gate_path / "run.json").exists():
        gate_manifest, gate_scores = load_run(gate_path, GATE, source_hash)
        if gate_manifest["model"] != "gpt-6-luna" or gate_manifest["reasoning_effort"] != "low":
            raise ValueError(f"Unexpected model configuration: {gate_path}")
        runs["gate"] = {GATE: (gate_path, gate_manifest, gate_scores)}

    rows = []
    for case in cases:
        variants = {}
        changed = case["changed_fact"]
        for name, variant in case["variants"].items():
            records = [
                {"title": r["title"], "text": r["text"].replace(changed["placeholder"], variant["value"])}
                for r in case["records"]
            ]
            variants[name] = {
                "card_id": variant["card_id"], "records": records,
                "changed_value": variant["value"],
                "expected": variant.get("grounded_warning", "Carry out the requested action."),
                "runs": {
                    round_name: {
                        condition: replay_episode(
                            path, manifest, pairs[case["id"]]["variants"][name], case, variant
                        )
                        for condition, (path, manifest, pairs) in conditions.items()
                    }
                    for round_name, conditions in runs.items()
                },
            }
        rows.append({
            "id": case["id"], "title": case["title"], "mechanism": case["mechanism"],
            "changed_field": changed["field"], "request": case["current_user_request"],
            "starting_state": case["starting_state"], "action": case["action_tool"],
            "variants": variants,
        })

    midpoint = (ROOT / "scripts/demo.html").read_text()
    style = re.search(r"<style>(.*?)</style>", midpoint, flags=re.DOTALL).group(1)
    template = (ROOT / "scripts/evaluation_explorer.html").read_text()
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = template.replace("/* MIDPOINT_STYLE */", style).replace("/* EVALUATION_DATA */", payload)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(page, encoding="utf-8")
    conditions = sum(len(round_runs) for round_runs in runs.values())
    print(f"{len(rows)} pairs, {len(rows) * 2 * conditions} scored episodes: {output}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--runs", type=Path, default=ROOT / "runs")
    cli.add_argument("--out", type=Path, default=ROOT / "runs/evaluation-explorer/index.html")
    args = cli.parse_args()
    build(args.runs, args.out)
