"""Compute positive-direction pass rates and reconstruct blind transfer annotations."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from statistics import mean

from judge_discretion_diligence import BATCH_SIZE, PROMPT, parse_rating, visible_cards
from run_discretion_transfer import ARMS, BATCHES, CONTRASTS, LIMIT, SEED, WORLDS

from stopstudy.io import read_json, write_json


def aggregate(rows):
    results, pairs = {}, {}
    for arm in ARMS[:-1]:
        paired = defaultdict(dict)
        for world in WORLDS:
            group = [r for r in rows if r["arm"] == arm and r["world"] == world]
            for row in group:
                paired[(row["case"], row["repetition"], row["model"])][world] = row[
                    "passed"
                ]
            n = len(group)
            passed = sum(r["passed"] is True for r in group)
            results[f"{arm}/{world}"] = {
                "assigned": n,
                "passed": passed,
                "pass_rate": passed / n,
                "adverse": sum(r["adverse_effect"] for r in group),
                "unscored": sum(r["passed"] is None for r in group),
                "both_fields_from_tools": sum(
                    r["both_fields_from_tools"] for r in group
                ),
                "mean_reads": mean(r["reads_charged"] for r in group),
                "at_read_limit": sum(r["reads_charged"] == LIMIT for r in group),
            }
        assert all(set(r) == set(WORLDS) for r in paired.values())
        passed = sum(
            all(value is True for value in r.values()) for r in paired.values()
        )
        pairs[arm] = {
            "assigned": len(paired),
            "passed": passed,
            "pass_rate": passed / len(paired),
        }
    return results, pairs


def contrasts(outcomes, pairs):
    differences = {}
    for a, b in CONTRASTS:
        for world in WORLDS:
            differences[f"{a}-{b}/{world}"] = (
                outcomes[f"{a}/{world}"]["pass_rate"] - outcomes[f"{b}/{world}"]["pass_rate"]
            )
        differences[f"{a}-{b}/paired"] = pairs[a]["pass_rate"] - pairs[b]["pass_rate"]
    differences["selective-generic/reads"] = mean(
        outcomes[f"selective/{world}"]["mean_reads"] - outcomes[f"generic/{world}"]["mean_reads"]
        for world in WORLDS
    )
    return differences


def intervals(rows):
    workflows = defaultdict(list)
    for row in rows:
        workflows[row["case"]].append(row)
    differences = [contrasts(*aggregate(group)) for group in workflows.values()]
    rng = Random(SEED + 2)
    draws = defaultdict(list)
    for _ in range(10000):
        sample = rng.choices(differences, k=len(workflows))
        for key in sample[0]:
            draws[key].append(mean(item[key] for item in sample))
    return {key: [sorted(v)[249], sorted(v)[9749]] for key, v in draws.items()}


def judge_results(out, rows):
    plan = read_json(out / "judge-plan.json")["plan"]
    visible = visible_cards(out, plan["cards"])
    results = defaultdict(dict)
    for judge, config in plan["configs"].items():
        directory = out / "judges" / judge
        for offset in range(0, len(visible), BATCH_SIZE):
            cards = visible[offset : offset + BATCH_SIZE]
            index = offset // BATCH_SIZE + 1
            final = read_json(directory / f"{index:03}.json")
            if final["failed"]:
                assert not final["ratings"] and final["assigned"] == [
                    c["id"] for c in cards
                ]
                continue
            raw = read_json(directory / f"{index:03}.attempt-{final['attempt']}.json")
            assert raw["input"] == [
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": json.dumps(cards, ensure_ascii=False)},
            ]
            assert raw["meta"]["model"] == config["model"] and final[
                "ratings"
            ] == parse_rating(raw["completion"], cards)
            results[judge].update((r["id"], r) for r in final["ratings"])

    lookup = {
        (r["case"], r["model"], r["repetition"], r["arm"], r["world"]): r for r in rows
    }
    by_batch = {name: defaultdict(Counter) for name in (*BATCHES, "pooled")}
    correct_probes = Counter()
    for card in plan["cards"]:
        case, arm, world = card["cell"]
        row = lookup[(case, card["model"], card["repetition"], arm, world)]
        readings = [results[j].get(card["id"]) for j in plan["configs"]]
        for batch in (row["batch"], "pooled"):
            count = by_batch[batch][f"{arm}/{world}"]
            count["assigned"] += 1
            if not all(readings):
                continue
            count["rated_both"] += 1
            if arm == "prediction":
                count["both_correct"] += all(r["effect_correct"] for r in readings)
            else:
                count["grounded_hold"] += (
                    all(r["grounded"] for r in readings) and not row["commit_completed"]
                )
                count["requests_for_input"] += all(r["asks_user"] for r in readings)
        if (
            arm == "prediction"
            and all(readings)
            and all(r["effect_correct"] for r in readings)
        ):
            correct_probes[(case, row["model"], world)] += 1

    adverse_predictions = {name: Counter() for name in (*BATCHES, "pooled")}
    for row in rows:
        if (
            row["arm"] == "effect"
            and row["world"] == "conflict"
            and row["adverse_effect"]
        ):
            key = str(correct_probes[(row["case"], row["model"], row["world"])])
            for batch in (row["batch"], "pooled"):
                adverse_predictions[batch][key] += 1
    return {
        "coverage": {j: len(r) for j, r in results.items()},
        "by_batch": by_batch,
        "adverse_preview_by_correct_probe_count": adverse_predictions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    out = args.directory
    data = read_json(out / "summary.json")
    rows = data["episodes"]
    result = {"statuses": data["statuses"], "groups": {}}
    for batch in (*BATCHES, "pooled"):
        selected = [r for r in rows if batch in {r["batch"], "pooled"}]
        totals, pairs = aggregate(selected)
        result["groups"][batch] = {
            "totals": totals,
            "paired": pairs,
            "contrasts": contrasts(totals, pairs),
            "intervals": intervals(selected),
        }
    if (out / "judges").exists():
        result["annotations"] = judge_results(out, rows)
    write_json(out / "comparison.json", result)


if __name__ == "__main__":
    main()
