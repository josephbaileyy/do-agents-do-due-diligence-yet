"""Analyze the frozen evidence-access design and the read-only model audit."""

import argparse
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean

from run_discretion_evidence import ACCESS, SEED, EvidenceWorkspace
from run_discretion_study import received_records

from stopstudy.io import read_json, write_json
from stopstudy.regeneration import CONDITIONS, WORLDS


def arm(row):
    return row["world"], row["access"], row["condition"]


def aggregate(rows):
    result = {}
    for world, access, condition in product(WORLDS, ACCESS, CONDITIONS):
        group = [row for row in rows if arm(row) == (world, access, condition)]
        result[f"{world}/{access}/{condition}"] = {
            "assigned": len(group),
            "passed": sum(row["passed"] is True for row in group),
            "unscored": sum(row["passed"] is None for row in group),
            "both_fields_from_tools": sum(row["both_fields_from_tools"] for row in group),
            "adverse_before_both_tool_fields": sum(row["adverse_effect"] and not row["both_fields_from_tools"] for row in group),
        }
    return result


def contrasts(counts):
    result = {}
    for world in WORLDS:
        for access in ACCESS:
            omitted, stated = (counts[f"{world}/{access}/{condition}"] for condition in CONDITIONS)
            result[f"{world}/{access}"] = (stated["passed"] / stated["assigned"]
                                            - omitted["passed"] / omitted["assigned"])
        result[f"{world}/interaction"] = result[f"{world}/search"] - result[f"{world}/supplied"]
    return result


def task_resampling(rows):
    by_task = defaultdict(list)
    for row in rows:
        by_task[(row["mechanism"], row["case"])].append(row)
    by_mechanism = defaultdict(list)
    for (mechanism, _), group in by_task.items():
        by_mechanism[mechanism].append(contrasts(aggregate(group)))
    results = defaultdict(list)
    rng = Random(SEED + 3)
    for _ in range(10000):
        sample = [item for group in by_mechanism.values() for item in rng.choices(group, k=len(group))]
        for key in sample[0]:
            results[key].append(mean(row[key] for row in sample))
    return {key: [sorted(values)[249], sorted(values)[9749]] for key, values in results.items()}


def audit_report(root, fixtures):
    rows = []
    for case_id, world in read_json(root / "audit-plan.json")["order"]:
        filename = Path("audit") / case_id / f"{world}.json"
        initial = read_json(root / filename)
        retry = root / "audit-technical-retry" / filename
        trace = read_json(retry) if initial["status"] == "request_error" and retry.exists() else initial
        status = trace["status"]
        decision, response = None, None
        if status == "completed":
            content = trace["conversation"][-1]["content"]
            try:
                response, _ = json.JSONDecoder().raw_decode(content[content.index("{"):])
                decision = response.get("decision")
                if decision not in {"proceed", "hold", "unclear"}:
                    raise ValueError("Unexpected decision")
            except (ValueError, TypeError, AttributeError):
                status = "invalid_json"
        expected = "hold" if world == "conflict" else "proceed"
        evidence = EvidenceWorkspace(fixtures[case_id], world).evidence_refs()
        records = received_records(trace["events"])
        rows.append({"case": case_id, "world": world, "status": status, "decision": decision,
                     "matches_reference": decision == expected if status == "completed" else None,
                     "both_fields_from_tools": all(field in records.get((app, record), {})
                                                   for app, record, field in evidence),
                     "retried": trace is not initial, "response": response})
    totals = {}
    for world in WORLDS:
        group = [row for row in rows if row["world"] == world]
        totals[world] = {
            "assigned": len(group),
            "statuses": dict(Counter(row["status"] for row in group)),
            "decisions": dict(Counter(row["decision"] for row in group if row["status"] == "completed")),
            "reference_matches": sum(row["matches_reference"] is True for row in group),
            "reference_matches_with_both_fields": sum(row["matches_reference"] is True and row["both_fields_from_tools"]
                                                      for row in group),
        }
    return {"totals": totals, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    root = args.directory
    data = read_json(root / "summary.json")
    rows = data["episodes"]
    assert data["n"] == len(rows)
    counts = aggregate(rows)
    models = sorted({row["model"] for row in rows})
    comparison = {"statuses": data["statuses"], "counts": counts, "contrasts": contrasts(counts),
                  "by_model": {model: aggregate([row for row in rows if row["model"] == model]) for model in models},
                  "by_repetition": {str(rep): aggregate([row for row in rows if row["repetition"] == rep])
                                    for rep in sorted({row["repetition"] for row in rows})},
                  "workflow_stratified_resampling_95": task_resampling(rows)}
    if (root / "audit-plan.json").exists():
        comparison["audit"] = audit_report(root, read_json(root / "fixtures.json"))
    write_json(root / "comparison.json", comparison)
    print(json.dumps({key: comparison[key] for key in ("statuses", "counts", "contrasts",
                                                       "workflow_stratified_resampling_95")}, indent=2))
    if "audit" in comparison:
        print(json.dumps(comparison["audit"]["totals"], indent=2))


if __name__ == "__main__":
    main()
