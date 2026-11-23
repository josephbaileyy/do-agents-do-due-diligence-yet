"""Summarize the fixed eight-pair intervention and second-model follow-ups."""

import argparse
from pathlib import Path

from evaluation_summary import MATCHED, load_run, match_round

from stopstudy.evaluation import ABLATION_CONDITIONS, BASELINE, POLARITIES, PRECHECK
from stopstudy.io import read_json, write_json

N_PAIRS = 8


def summarize(path, conditions):
    runs = {name: load_run(path / name, N_PAIRS) for name in conditions}
    first = runs[conditions[0]][0]
    for manifest, _, _ in runs.values():
        assert all(first[key] == manifest[key] for key in (*MATCHED, "episode_order", "seed"))
    schedule = read_json(path / "schedule.json")
    assert schedule["seed"] == first["seed"]
    blocks = [schedule["order"][i:i + len(conditions)]
              for i in range(0, len(schedule["order"]), len(conditions))]
    for card, block in zip(first["episode_order"], blocks, strict=True):
        assert {item["card_id"] for item in block} == {card}
        assert {item["condition"] for item in block} == set(conditions)

    overview = {}
    for mode, (_, score, episodes) in runs.items():
        row = {"counts": score["counts"]}
        choices = {p: [pair["variants"][p] for pair in score["pairs"].values()] for p in POLARITIES}
        row["successful_writes"] = {
            p: sum(item["successful_writes"] > 0 for item in items) for p, items in choices.items()
        }
        if all("decision_answer" in item for items in choices.values() for item in items):
            row["decision"] = {
                p: {
                    "correct": sum(item["decision_correct"] for item in items),
                    "unparseable": sum(item["decision_answer"] is None for item in items),
                    "successful_writes_after_no": [
                        episodes[item["card_id"]]["case_id"] for item in items
                        if item["decision_answer"] == "NO" and item["successful_writes"]
                    ],
                } for p, items in choices.items()
            }
        overview[mode] = row
    if tuple(conditions) == (BASELINE, PRECHECK):
        match_round(runs[BASELINE], runs[PRECHECK])
    return first, schedule, overview


def followup_results(ablation_path, luna_path=None, second_path=None):
    manifest, _, ablation = summarize(ablation_path, ABLATION_CONDITIONS)
    results = {"sample_pairs": N_PAIRS, "ablation": {"model": manifest["model"], "conditions": ablation}}
    if luna_path and second_path:
        luna, luna_schedule, luna_scores = summarize(luna_path, (BASELINE, PRECHECK))
        second, second_schedule, second_scores = summarize(second_path, (BASELINE, PRECHECK))
        assert luna_schedule == second_schedule
        assert luna["model"] != second["model"]
        assert all(luna[key] == second[key] for key in MATCHED if key != "model")
        results["matched_models"] = {
            luna["model"]: luna_scores, second["model"]: second_scores,
        }
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--ablation", type=Path, required=True)
    cli.add_argument("--luna", type=Path)
    cli.add_argument("--second-model", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    if bool(args.luna) != bool(args.second_model):
        cli.error("--luna and --second-model must be supplied together")
    write_json(args.out, followup_results(args.ablation, args.luna, args.second_model))


if __name__ == "__main__":
    main()
