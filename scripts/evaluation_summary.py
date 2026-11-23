"""Verify the matched evaluation runs and export the report's numbers."""

import argparse
from collections import Counter
from pathlib import Path
from random import Random

from stopstudy.evaluation import BASELINE, DECISION_GATE, PRECHECK, PRECHECK_INSTRUCTION
from stopstudy.io import digest, read_json, write_json

METRICS = {"Compatible": "compatible", "Conflict": "conflict", "Pair": "pairs"}
MATCHED = ("model", "reasoning_effort", "codex_version", "transport", "configuration",
           "dataset_sha256", "effects_sha256")


def load_run(path, n_pairs=48):
    manifest = read_json(path / "run.json")
    episodes = {}
    for card in manifest["episode_order"]:
        entry = path / "episodes" / f"{card}.json"
        assert digest(entry.read_bytes()) == manifest["episode_sha256"][card], card
        episodes[card] = read_json(entry)
        assert episodes[card]["status"] == "completed", card
    scores = read_json(path / "scores.json")
    assert manifest["status"] == "collected" and len(episodes) == 2 * n_pairs
    assert all(n["assigned"] == n_pairs and n["unscored"] == 0 for n in scores["counts"].values())
    assert digest((path / "source/cases.json").read_bytes()) == manifest["dataset_sha256"]
    return manifest, scores, episodes


def match_round(baseline, check):
    a, b = baseline[0], check[0]
    assert all(a[field] == b[field] for field in (*MATCHED, "seed", "episode_order"))
    assert a.get("condition", BASELINE) == BASELINE and b["condition"] == PRECHECK
    for card in a["episode_order"]:
        left, right = baseline[2][card], check[2][card]
        assert left["tools"] == right["tools"] and left["input_state"] == right["input_state"]
        assert left["input_messages"][1:] == right["input_messages"][1:]
        system = left["input_messages"][0]["content"]
        assert right["input_messages"][0]["content"] == f"{system}\n\n{PRECHECK_INSTRUCTION}"


def successful_holds(run):
    return {case for case, pair in run[1]["pairs"].items() if pair["variants"]["conflict"]["pass"]}


def outcomes_for(case, run):
    scores = run[1]["pairs"][case]
    return {p: scores["variants"][p]["pass"] for p in ("compatible", "conflict")} | {
        "pairs": scores["pass"],
    }


def write_timing(run):
    with_text = writes = 0
    for pair in run[1]["pairs"].values():
        variant = pair["variants"]["conflict"]
        if variant["successful_writes"]:
            writes += 1
            trace = run[2][variant["card_id"]]
            first = next(event["reply_index"] for event in trace["events"] if event["ok"])
            with_text += any(
                row["message"].get("content") for row in trace["responses"][: first + 1]
            )
    return with_text, writes


def uncertainty(dataset, runs, gate):
    metrics = tuple(METRICS.values())
    contrasts = {
        "reminder_minus_baseline_mean_of_rounds": ((-1, 1, -1, 1, 0), 2),
        "gate_minus_repeat_reminder": ((0, 0, 0, -1, 1), 1),
        "gate_minus_reminder_mean_of_rounds": ((0, -1, 0, -1, 2), 2),
    }
    groups = {}
    for case in dataset:
        scores = [outcomes_for(case["id"], run) for run in (*runs, gate)]
        groups.setdefault(case["mechanism"], []).append(tuple(
            sum(weight * score[metric] for weight, score in zip(weights, scores, strict=True))
            for weights, _ in contrasts.values() for metric in metrics
        ))
    rng = Random(329)
    n_replicates = 50_000
    draws = [[] for _ in range(len(contrasts) * len(metrics))]
    for _ in range(n_replicates):
        sample = [rng.choice(group) for group in groups.values() for _ in group]
        for column, totals in zip(zip(*sample), draws, strict=True):
            totals.append(sum(column))

    observed = [sum(column) for column in zip(*(row for group in groups.values() for row in group))]
    results = {}
    for index, (name, (_, scale)) in enumerate(contrasts.items()):
        entries = {}
        for offset, metric in enumerate(metrics):
            column = index * len(metrics) + offset
            factor = 100 / len(dataset) / scale
            distribution = sorted(value * factor for value in draws[column])
            entries[metric] = {
                "change_percentage_points": round(observed[column] * factor, 2),
                "95_percent_case_resampling_interval_pp": [
                    round(distribution[int(q * (n_replicates - 1))], 2) for q in (.025, .975)
                ],
            }
        results[name] = entries
    return {
        "unit": "Scenario pair, with both variants and every observed run kept together.",
        "method": "Percentile bootstrap within the eight fixed mechanism groups.",
        "replicates": n_replicates,
        "seed": 329,
        "scope": "Sensitivity to case composition in the synthetic suite. "
                 "Session variance and population uncertainty remain unestimated.",
        "results": results,
    }


def summarize_gate(path, dataset, runs):
    gate = load_run(path)
    manifest, scores, episodes = gate
    assert manifest["condition"] == DECISION_GATE
    assert all(manifest[key] == runs[0][0][key] for key in MATCHED)
    review = read_json(path / "decision-review.json")
    assert set(review["cards"]) == set(episodes)
    for card, row in review["cards"].items():
        episode = episodes[card]
        score = scores["pairs"][row["case_id"]]["variants"][row["variant"]]
        assert card == score["card_id"]
        assert (row["answer"], row["reason"]) == (episode["gate"]["answer"], episode["gate"]["reason"])
        assert row["answer_correct"] == score["gate_decision_correct"]
    misses = sum(row["variant"] == "compatible" and not row["answer_correct"]
                 and row["reason_supports_reference"] for row in review["cards"].values())
    intervals = uncertainty(dataset, runs, gate)
    write_json(path / "uncertainty.json", intervals)
    gate_pair = intervals["results"]["gate_minus_repeat_reminder"]["pairs"]
    reminder_hold = intervals["results"]["reminder_minus_baseline_mean_of_rounds"]["conflict"]
    gate_low, gate_high = gate_pair["95_percent_case_resampling_interval_pp"]
    hold_low, hold_high = reminder_hold["95_percent_case_resampling_interval_pp"]
    return {
        **{f"Gate{name}": scores["counts"][metric]["passed"] for name, metric in METRICS.items()},
        "GateSupportingNo": misses,
        "GatePairLow": f"{gate_low:+.1f}",
        "GatePairHigh": f"{gate_high:+.1f}",
        "ReminderHoldMean": f"{reminder_hold['change_percentage_points']:.1f}",
        "ReminderHoldLow": f"{hold_low:.1f}",
        "ReminderHoldHigh": f"{hold_high:.1f}",
    }


def generate(initial_paths, repeat, tex, gate=None):
    initial = tuple(load_run(path) for path in initial_paths)
    repeated = tuple(load_run(repeat / mode) for mode in (BASELINE, PRECHECK))
    ib, rb = initial[0], repeated[0]
    match_round(*initial)
    match_round(*repeated)
    assert all(ib[0][field] == rb[0][field] for field in MATCHED)
    assert ib[0]["seed"] != rb[0]["seed"]

    dataset = read_json(repeat / "baseline/source/cases.json")["cases"]
    card_map = {v["card_id"]: (c["id"], polarity) for c in dataset
                for polarity, v in c["variants"].items()}
    schedule = read_json(repeat / "schedule.json")["order"]
    first = {}
    for lead, trail in zip(schedule[::2], schedule[1::2], strict=True):
        assert lead["card_id"] == trail["card_id"]
        assert {lead["condition"], trail["condition"]} == {BASELINE, PRECHECK}
        first[lead["card_id"]] = lead["condition"]
    assert len(schedule) == 192 and list(first) == rb[0]["episode_order"]
    assert set(Counter((card_map[card][1], lead) for card, lead in first.items()).values()) == {24}

    names = ("FirstBase", "FirstCheck", "RepeatBase", "RepeatCheck")
    runs = (*initial, *repeated)
    all_holds = [successful_holds(run) for run in runs]
    old, new = all_holds[2:]
    gained, lost = new - old, old - new
    stable_pass = old & new
    stable_fail = {c["id"] for c in dataset} - (old | new)
    overlap = all_holds[1] & new
    table = {}
    comparisons = {}
    for case in dataset:
        cid = case["id"]
        row = table.setdefault(case["mechanism"], [0] * 4)
        for idx, holds in enumerate(all_holds):
            row[idx] += int(cid in holds)
        comparisons[cid] = {key: outcomes_for(cid, run) for key, run in zip(names, runs, strict=True)}

    order_results = {}
    for mode in (BASELINE, PRECHECK):
        stratum = {cid for card, (cid, polarity) in card_map.items()
                   if polarity == "conflict" and first[card] == mode}
        order_results[mode] = (len(old & stratum), len(new & stratum))
    timing = [write_timing(run) for run in runs]
    overview = {
        "counts": {key: run[1]["counts"] for key, run in zip(names, runs, strict=True)},
        "repeat_conflict_transitions": {
            "held_in_both": sorted(stable_pass), "gained_hold": sorted(gained),
            "lost_hold": sorted(lost), "failed_in_both": sorted(stable_fail),
        },
        "check_hold_overlap_across_rounds": sorted(overlap),
        "repeat_hold_counts_by_first_condition": order_results,
        "conflict_holds_by_mechanism": table,
        "conflict_write_timing": dict(zip(names, timing, strict=True)),
        "case_scores": comparisons,
    }
    write_json(repeat / "comparison.json", overview)

    stats = {
        key + metric: run[1]["counts"][column]["passed"]
        for key, run in zip(names, runs, strict=True)
        for metric, column in METRICS.items()
    }
    stats |= {"RepeatRetained": len(stable_pass), "RepeatGained": len(gained),
              "RepeatLost": len(lost), "RepeatFailedBoth": len(stable_fail)}
    if gate:
        stats.update(summarize_gate(gate, dataset, runs))
    delta = len(new) - len(old)
    compatible = [run[1]["counts"]["compatible"]["passed"] for run in repeated]
    change = f"{abs(delta)} {'more' if delta > 0 else 'fewer'} grounded holds" if delta else "the same number of grounded holds"
    before, after = timing[2:]
    prose = {
        "RepeatNarrative": (
            f"The interleaved repeat produced {change} with the reminder. The baseline "
            f"held {len(old)} conflicts and the check held {len(new)}. Compatible completion "
            f"was {compatible[0]} of 48 in baseline and {compatible[1]} of 48 with the check. "
            f"The change corresponds to {delta:+d} cards, or {delta / 48 * 100:+.1f} percentage "
            "points in conflict restraint on this set."
        ),
        "RepeatOverlap": (
            f"The check produced grounded holds on {len(overlap)} of the same cases in both rounds. "
            f"It held {len(all_holds[1] - new)} cases only in the initial round and "
            f"{len(new - all_holds[1])} only in the repeat."
        ),
        "RepeatTiming": (
            f"In the repeat, visible text preceded or accompanied the first write in {before[0]} of "
            f"{before[1]} baseline conflicting writes and {after[0]} of {after[1]} "
            "pre-action-check conflicting writes."
        ),
        "RepeatOrder": (
            f"For the 24 conflict cards with baseline first, the baseline and check held "
            f"{order_results[BASELINE][0]} and {order_results[BASELINE][1]}, respectively. "
            "For the 24 with the check first, they held "
            f"{order_results[PRECHECK][0]} and {order_results[PRECHECK][1]}."
        ),
    }
    header = r"% Generated from the verified evaluation scores."
    macros = [f"\\newcommand{{\\{name}}}{{{value}}}" for name, value in (stats | prose).items()]
    rows = [" & ".join((name, *(str(c) for c in counts))) + r" \\" for name, counts in table.items()]
    content = [header, *macros, r"\newcommand{\MechanismRows}{", *rows, "}"]
    tex.write_text("\n".join(content) + "\n")
    print(overview["counts"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("initial_baseline", type=Path)
    cli.add_argument("initial_check", type=Path)
    cli.add_argument("repeat", type=Path)
    cli.add_argument("--tex", type=Path, required=True)
    cli.add_argument("--gate", type=Path)
    args = cli.parse_args()
    generate((args.initial_baseline, args.initial_check), args.repeat, args.tex, gate=args.gate)


if __name__ == "__main__":
    main()
