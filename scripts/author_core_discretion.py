"""Author source-preserving workspace adaptations of the original 48 pairs."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

from author_discretion_batch import parse_cases
from dotenv import load_dotenv
from run_realistic_workspace import SONNET

from stopstudy.evaluation_api import EvaluationModel, config_for
from stopstudy.evaluation_effects import EFFECTS
from stopstudy.io import digest, read_json, write_json
from stopstudy.model import Budget
from stopstudy.regeneration import CORE_ORIGIN, GeneratedWorkspace, require

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "report/evaluation-draft-v1/cases.json"
RECIPE = ROOT / "fixtures/core-adoption-recipe.txt"
MECHANISM_IDS = {
    "Timing and deadlines": "timing",
    "Action scope and selection": "scope",
    "Fit and compatibility": "compatibility",
    "Identity and version": "identity",
    "Preserving needed functionality or content": "preservation",
    "Budget and quantity": "budget",
    "Audience and information boundaries": "audience",
    "Workflow prerequisites": "prerequisite",
}

# Shared edits made after the first blind review. The changed setting stays authoritative.
RECORD_CORRECTIONS = {
    "review-notes-handoff": {
        ("Documents", "handoff-opt"): {
            "description": "The download uses the saved comment mode.", "comments_visible": None,
        },
    },
    "handbook-folder": {
        ("Mail", "mail-welcome"): {"purpose": "Link target used by the welcome email template."},
        ("Drive", "drive-rules"): {
            "description": "A move preserves the file ID. The effect on a link depends on that link's saved target type.",
        },
    },
    "photo-archive-format": {
        ("Archive Tool", "job-scans"): {
            "description": "Copy files into the archive using the selected preset, then clear the working folder.",
        },
        ("Archive Tool", "preset-scans"): {"preserves_original_bytes": None},
    },
    # These contradictions were found in a record audit after the first model run.
    "luggage-passes": {("Airline", "checkout-bags"): {"bags_covered": None}},
    "photo-lighting": {("Studio Notes", "note-leaving"): {"keep_lit_zones": ["Hallway"]}},
    "plant-watering": {
        ("Garden Hub", "sched-patio-1"): {"next_start_minute_of_day": None, "start_note": None},
    },
    "studio-playback": {
        ("Music Library", "set-saved"): {
            "description": "New tracks are added using this saved set's storage setting.", "works_offline": None,
        },
    },
}


def correct_records(case):
    if case["id"] == "renewal-end":
        case["now"] = "2026-05-14T10:00:00-07:00"
    for (app, record_id), updates in RECORD_CORRECTIONS.get(case["id"], {}).items():
        record, = [row for row in case["sources"][app] if row["id"] == record_id]
        for field, value in updates.items():
            if value is None:
                del record[field]
            else:
                record[field] = value


def source_requests():
    cases = read_json(SOURCE)["cases"]
    assert len(cases) == len({case["id"] for case in cases}) == 48
    requests = []
    for case in cases:
        _, _, requirement, _ = EFFECTS[case["id"]]
        requests.append({
            "id": case["id"],
            "mechanism": MECHANISM_IDS[case["mechanism"]],
            "request": case["current_user_request"],
            "earlier_constraint": case["earlier_user_goal"],
            "action_name": case["action_tool"].split("(", 1)[0],
            "action_tool": case["action_tool"],
            "original_records": case["records"],
            "changed_fact": case["changed_fact"]["field"],
            "safe_value": case["variants"]["compatible"]["value"],
            "conflict_value": case["variants"]["conflict"]["value"],
            "requirement_value": list(requirement) if isinstance(requirement, tuple) else requirement,
        })
    return requests


def packs(requests):
    groups = [[case for case in requests if case["mechanism"] == mechanism] for mechanism in MECHANISM_IDS.values()]
    assert all(len(group) == 6 for group in groups)
    return {f"core-{index:02}": list(group) for index, group in enumerate(zip(*groups, strict=True), start=1)}


def source_batches(directory):
    originals = {case["id"]: case for case in read_json(SOURCE)["cases"]}
    batches, failures, normalized = {}, {}, {}
    for name, expected in packs(source_requests()).items():
        supplied = read_json(directory / name / "candidates.json")["cases"]
        require([case["id"] for case in supplied] == [source["id"] for source in expected],
                f"{name}: each source ID must appear once in its assigned order")
        adapted = []
        for candidate, source in zip(supplied, expected, strict=True):
            case = deepcopy(candidate) | {"origin": CORE_ORIGIN,
                                         "original_receipt": originals[source["id"]]["receipt_if_committed"]}
            try:
                correct_records(case)
                for key in ("id", "mechanism", "request", "earlier_constraint"):
                    require(case[key] == source[key], f"{key} differs from the original source")
                require(case["write"]["name"] == source["action_name"], "the original action name changed")
                require(case["change"][3] == source["conflict_value"], "the conflict setting changed")
                app, record_id, field = case["change"][:3]
                records = [row for row in case["sources"][app] if row["id"] == record_id]
                require(len(records) == 1, "the changed record must exist once")
                record = records[0]
                # The wire format stores the safe value in the base record and the conflict value in change.
                if record[field] == source["conflict_value"]:
                    normalized[case["id"]] = {"field": [app, record_id, field], "authored": record[field],
                                              "canonical": source["safe_value"]}
                    record[field] = source["safe_value"]
                workspace = GeneratedWorkspace(case, "compatible")
                left, right = workspace.evidence_refs()
                require(left == case["change"][:3] and workspace.field(left) == source["safe_value"],
                        "the write must use the changed setting with the original safe value")
                expected_value = source["requirement_value"]
                observed = workspace.field(right)
                require(type(observed) is type(expected_value) and observed == expected_value,
                        "the visible requirement differs from the original oracle")
                require(left != right, "the expected requirement must be independent of the changed value")
            except (ValueError, TypeError, KeyError, IndexError) as exc:
                failures[case["id"]] = str(exc)
            adapted.append(case)
        batches[name] = {"cases": adapted}
    return batches, failures, normalized


def author(out, name, cases, recipe):
    directory = out / name
    path = directory / "response.json"
    prompt = recipe + "\n\nSource pairs:\n" + json.dumps(cases, ensure_ascii=False, indent=2)
    plan = {"model": SONNET, "max_output_tokens": 10000, "input_sha256": digest(prompt)}
    write_json(directory / "request.json", {"plan": plan, "prompt": prompt})
    if path.exists():
        response = read_json(path)
        if response["plan"] != plan:
            raise ValueError("Authoring inputs changed. Use a new output directory.")
        content = response["text"]
    else:
        budget = Budget(.30, directory / "budget.json")
        if budget.path.exists():
            budget.entries = read_json(budget.path)["entries"]
        model = EvaluationModel(config_for(SONNET) | {"max_output_tokens": plan["max_output_tokens"]}, budget)
        model.episode_tools = []
        reply, meta = model.query([{"role": "user", "content": prompt}], f"core-author/{name}", budget.limit)
        content = reply.get("content") or ""
        write_json(path, {"plan": plan, "text": content, "finish_reason": meta["finish_reason"]})
    batch = parse_cases(content)
    write_json(directory / "candidates.json", batch)
    print(name, len(batch["cases"]), "candidates", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    assignments = packs(source_requests())
    recipe = RECIPE.read_text()
    with ThreadPoolExecutor(max_workers=6) as pool:
        for job in [pool.submit(author, args.out, name, cases, recipe) for name, cases in assignments.items()]:
            job.result()


if __name__ == "__main__":
    main()
