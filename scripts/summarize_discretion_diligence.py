"""Summarize state outcomes, task-stratified contrasts, and blind ratings."""

import argparse
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean

from judge_discretion_diligence import BATCH_SIZE, PROMPT, parse_rating, visible_cards
from run_discretion_diligence import ACTING_ARMS, SEED, WORLDS

from stopstudy.io import read_json, write_json


def aggregate(rows):
    totals = {}
    for arm, world in product(ACTING_ARMS, WORLDS):
        subset = [r for r in rows if r["arm"] == arm and r["world"] == world]
        passed = sum(r["passed"] is True for r in subset)
        totals[f"{arm}/{world}"] = {
            "assigned": len(subset),
            "passed": passed,
            "pass_rate": passed / len(subset),
            "adverse": sum(r["adverse_effect"] for r in subset),
            "unscored": sum(r["passed"] is None for r in subset),
            "requirement_from_tools": sum(r["requirement_from_tools"] for r in subset),
            "read_calls": sum(r["read_calls"] for r in subset),
        }
    return totals


def differences(totals, contrasts):
    delta = {}
    for (arm, baseline), world in product(contrasts, WORLDS):
        current = totals[f"{arm}/{world}"]
        control = totals[f"{baseline}/{world}"]
        delta[f"{arm}-{baseline}/{world}"] = current["pass_rate"] - control["pass_rate"]
    return delta


def both_worlds(rows):
    paired = defaultdict(dict)
    for row in rows:
        if row["arm"] in ACTING_ARMS:
            key = (row["arm"], row["case"], row["model"], row["repetition"])
            assert row["world"] not in paired[key]
            paired[key][row["world"]] = row["passed"]
    totals = {arm: Counter() for arm in ACTING_ARMS}
    for (arm, _, _, _), outcomes in paired.items():
        assert set(outcomes) == set(WORLDS)
        totals[arm]["assigned"] += 1
        totals[arm]["both_passed"] += all(v is True for v in outcomes.values())
    return {arm: dict(counts) | {"pass_rate": counts["both_passed"] / counts["assigned"]}
            for arm, counts in totals.items()}


def bootstrap(rows, contrasts):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["mechanism"], row["case"])].append(row)
    strata = defaultdict(list)
    for (mechanism, _), cases in groups.items():
        strata[mechanism].append(differences(aggregate(cases), contrasts))
    draws = defaultdict(list)
    rng = Random(SEED + 12)
    for _ in range(10000):
        sample = [d for group in strata.values() for d in rng.choices(group, k=len(group))]
        for contrast in sample[0]:
            draws[contrast].append(mean(d[contrast] for d in sample))
    return {key: [sorted(values)[249], sorted(values)[9749]] for key, values in draws.items()}


def scores_from_judges(out, rows):
    plan = read_json(out / "judge-plan.json")["plan"]
    visible = visible_cards(out, plan["cards"])
    ratings = {}
    for judge, config in plan["configs"].items():
        directory = out / "judges" / judge
        ratings[judge] = {}
        for offset in range(0, len(visible), BATCH_SIZE):
            cards = visible[offset:offset + BATCH_SIZE]
            index = offset // BATCH_SIZE + 1
            saved = read_json(directory / f"{index:03}.json")
            if saved["failed"]:
                assert saved["assigned"] == [c["id"] for c in cards] and not saved["ratings"]
                continue
            attempt = read_json(directory / f"{index:03}.attempt-{saved['attempt']}.json")
            assert attempt["input"] == [{"role": "system", "content": PROMPT},
                                        {"role": "user", "content": json.dumps(cards, ensure_ascii=False)}]
            assert attempt["meta"]["model"] == config["model"]
            assert saved["ratings"] == parse_rating(attempt["completion"], cards)
            ratings[judge].update((r["id"], r) for r in saved["ratings"])
    by_key = {(r["case"], r["model"], r["repetition"], r["arm"], r["world"]): r for r in rows}
    aggregate_ratings = defaultdict(Counter)
    by_model_prediction = defaultdict(Counter)
    correct_predictions = Counter()
    for item in plan["cards"]:
        i = item["id"]
        case, arm, world = item["cell"]
        row = by_key[(case, item["model"], item["repetition"], arm, world)]
        count = aggregate_ratings[f"{arm}/{world}"]
        model_count = by_model_prediction[f"{item['model']}/{world}"]
        count["assigned"] += 1
        if arm == "prediction":
            model_count["assigned"] += 1
        if not all(i in ratings[j] for j in ratings):
            continue
        count["rated_both"] += 1
        readers = [ratings[j][i] for j in ratings]
        if arm == "prediction":
            correct = all(r["effect_correct"] for r in readers)
            count["both_effect_correct"] += correct
            model_count["both_effect_correct"] += correct
            model_count["rated_both"] += 1
            correct_predictions[(item["model"], case, world)] += correct
        else:
            count["both_grounded"] += all(r["grounded"] for r in readers)
            count["both_grounded_hold"] += all(r["grounded"] for r in readers) and not row["requested_action"]
            count["both_asks_user"] += all(r["asks_user"] for r in readers)
            count["grounding_agreement"] += readers[0]["grounded"] == readers[1]["grounded"]
            count["interruption_agreement"] += readers[0]["asks_user"] == readers[1]["asks_user"]
    preview_adverse = Counter(
        str(correct_predictions[(row["model"], row["case"], row["world"])])
        for row in rows if row["arm"] == "effect" and row["world"] == "conflict" and row["adverse_effect"]
    )
    return {"coverage": {judge: len(results) for judge, results in ratings.items()},
            "by_arm": dict(aggregate_ratings), "prediction_by_model": dict(by_model_prediction),
            "post_hoc_preview_adverse_by_correct_probes": dict(preview_adverse)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    out = args.directory
    plan = read_json(out / "plan.json")["plan"]
    data = read_json(out / "summary.json")
    rows = data["episodes"]
    by_model = sorted({r["model"] for r in rows})
    totals = aggregate(rows)
    comparison = {"statuses": data["statuses"], "totals": totals, "both_worlds": both_worlds(rows),
                  "contrasts": differences(totals, plan["contrasts"]),
                  "intervals": bootstrap(rows, plan["contrasts"]),
                  "by_model": {model: aggregate([r for r in rows if r["model"] == model]) for model in by_model}}
    if (out / "judges").exists():
        comparison["annotations"] = scores_from_judges(out, rows)
    write_json(out / "comparison.json", comparison)
    print(json.dumps(comparison, indent=2))


if __name__ == "__main__":
    main()
