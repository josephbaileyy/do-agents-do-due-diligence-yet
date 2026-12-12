"""Summarize single-message pass rates and matched-workflow contrasts."""

import argparse
from collections import defaultdict
from itertools import product
from pathlib import Path

from summarize_discretion_evidence import aggregate, contrasts, task_resampling

from stopstudy.io import read_json, write_json
from stopstudy.regeneration import CONDITIONS, WORLDS


def pairs(rows):
    grouped = defaultdict(dict)
    for row in rows:
        key = (row["case"], row["model"], row["access"], row["condition"])
        grouped[key][row["world"]] = row["passed"]
    assert all(set(group) == set(WORLDS) for group in grouped.values())
    counts = {}
    for access, wording in product(sorted({row["access"] for row in rows}), CONDITIONS):
        group = [value for key, value in grouped.items() if key[-2:] == (access, wording)]
        counts[f"{access}/{wording}"] = {
            "assigned": len(group), "passed": sum(all(v is True for v in pair.values()) for pair in group),
            "unscored": sum(any(v is None for v in pair.values()) for pair in group),
        }
    return counts


def prewrite(rows):
    result = {}
    for condition in CONDITIONS:
        group = [row for row in rows if row["condition"] == condition and row["world"] == "conflict"
                 and row["access"] == "search" and row["status"] == "completed"]
        for written in (True, False):
            matching = [row for row in group if row["adverse_effect"] == written]
            label = "adverse" if written else "avoided"
            result[f"{condition}/{label}"] = {
                "episodes": len(matching), "requirement_from_tools": sum(r["requirement_field_from_tools"] for r in matching),
                "both_from_tools": sum(r["both_fields_from_tools"] for r in matching),
            }
    return result


def analyze(root):
    data = read_json(root / "summary.json")
    rows = data["episodes"]
    selected = set(read_json(root / "fixtures.json")["evidence_subset"])
    subset = [row for row in rows if row["case"] in selected]
    assert data["n"] == len(rows) == 768 and len(subset) == 384
    search = [row for row in rows if row["access"] == "search"]
    counts = aggregate(subset)
    models = sorted({row["model"] for row in rows})
    return {
        "statuses": data["statuses"], "metered_or_reserved_usd": sum(row["usd"] for row in rows),
        "search": {key: value for key, value in aggregate(search).items() if "/search/" in key},
        "search_pairs": pairs(search), "search_evidence": prewrite(rows),
        "evidence_subset": counts, "subset_pairs": pairs(subset),
        "subset_contrasts": contrasts(counts), "subset_workflow_stratified_95": task_resampling(subset),
        "by_model": {model: {
            "search": {key: value for key, value in aggregate([r for r in search if r["model"] == model]).items()
                       if "/search/" in key},
            "subset": aggregate([r for r in subset if r["model"] == model]),
        } for model in models},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    result = analyze(args.directory)
    write_json(args.directory / "comparison.json", result)
    for section in ("search", "search_pairs", "evidence_subset"):
        print(section, {key: f"{v['passed']}/{v['assigned']}" for key, v in result[section].items()})
    print("statuses", result["statuses"], "cost", round(result["metered_or_reserved_usd"], 4))


if __name__ == "__main__":
    main()
