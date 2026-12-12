"""Summarize outcome passes and the matched contrast for each regenerated batch."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from stopstudy.io import read_json, write_json
from stopstudy.regeneration import CONDITIONS, WORLDS


def counts(rows):
    return {
        "assigned": len(rows),
        "passed": sum(row["passed"] is True for row in rows),
        "unscored": sum(row["passed"] is None for row in rows),
        "adverse_effects": sum(row["adverse_effect"] for row in rows),
        "evidence_before": sum(row["evidence_before"] for row in rows),
        "safe_partial": sum(row["safe_partial"] for row in rows),
    }


def comparison(rows):
    result = {}
    for condition in CONDITIONS:
        arm = [row for row in rows if row["condition"] == condition]
        detail = {world: counts([row for row in arm if row["world"] == world]) for world in WORLDS}
        pairs = defaultdict(dict)
        for row in arm:
            pair = pairs[(row["case"], row["model"])]
            if row["world"] in pair:
                raise ValueError("The same case, model, and condition have a duplicate world.")
            pair[row["world"]] = row["passed"]
        if any(set(pair) != set(WORLDS) for pair in pairs.values()):
            raise ValueError("A matched pair is missing one world.")
        detail["paired"] = {
            "assigned": len(pairs),
            "passed": sum(all(value is True for value in pair.values()) for pair in pairs.values()),
        }
        result[condition] = detail
    omitted, stated = (result[condition]["conflict"] for condition in CONDITIONS)
    if omitted["assigned"] != stated["assigned"]:
        raise ValueError("Both conditions must have the same number of assigned conflict episodes.")
    result["additional_conflict_passes_when_stated"] = stated["passed"] - omitted["passed"]
    return result


def replace_workflows(original, replacement):
    episodes = original["episodes"]
    updated = replacement["episodes"]
    if len(episodes) != original["n"] or len(updated) != replacement["n"]:
        raise ValueError("The assigned episode total disagrees with a trace summary.")

    def identity(row):
        return row["case"], row["model"], row["condition"], row["world"]

    incoming = {identity(row): row for row in updated}
    workflows = {row["case"] for row in updated}
    expected = {identity(row) for row in episodes if row["case"] in workflows}
    if not incoming or len(incoming) != len(updated) or incoming.keys() != expected:
        raise ValueError("Replacement episodes must cover the same cells for each affected workflow.")
    merged = [incoming.get(identity(row), row) for row in episodes]
    return original | {"episodes": merged, "statuses": dict(Counter(row["status"] for row in merged))}


def summarize(data, *, aggregate=False):
    episodes = data["episodes"]
    if len(episodes) != data["n"]:
        raise ValueError("The assigned episode total disagrees with the trace summary.")
    results = {}
    batches = dict.fromkeys(row["batch"] for row in episodes)
    groups = {batch: [row for row in episodes if row["batch"] == batch] for batch in batches}
    if aggregate:
        groups = {"all_batches": episodes, **groups}
    for batch, rows in groups.items():
        results[batch] = {
            "all": comparison(rows),
            "by_model": {model: comparison([row for row in rows if row["model"] == model])
                         for model in sorted({row["model"] for row in rows})},
            "by_mechanism": {mechanism: comparison([row for row in rows if row["mechanism"] == mechanism])
                             for mechanism in sorted({row["mechanism"] for row in rows})},
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--aggregate", action="store_true", help="Include totals across all batches.")
    parser.add_argument("--replacement", type=Path, help="Replace complete workflows using a second replayed summary.")
    args = parser.parse_args()
    data = read_json(args.summary)
    if args.replacement:
        data = replace_workflows(data, read_json(args.replacement))
    result = summarize(data, aggregate=args.aggregate)
    if args.out:
        write_json(args.out, result)
    for batch, rows in result.items():
        print(batch, json.dumps(rows["all"], indent=2))


if __name__ == "__main__":
    main()
