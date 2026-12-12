"""Estimate policy-dependent packet utility and fit a title-only preference ranker."""

import argparse
import math
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from random import Random
from statistics import mean

from run_cue_pilot import PROJECT

from stopstudy.io import read_json, write_json

RUN = PROJECT / "packet-values"
STOP = {
    "the",
    "a",
    "for",
    "to",
    "on",
    "of",
    "by",
    "my",
    "our",
    "this",
    "that",
    "in",
    "from",
    "with",
    "before",
    "so",
    "can",
    "have",
    "it",
    "its",
    "and",
}
POLICY = {
    "policy",
    "terms",
    "requirement",
    "authorization",
    "permission",
    "allowed",
    "limit",
    "budget",
    "deadline",
    "clearance",
}
SETTING = {
    "current",
    "saved",
    "suggested",
    "proposed",
    "draft",
    "target",
    "quote",
    "order",
    "profile",
    "details",
    "scheduled",
    "offer",
}
RECORD = {
    "plan",
    "notes",
    "schedule",
    "checklist",
    "agreement",
    "receipt",
    "handbook",
    "status",
    "support",
    "release",
}


def tokens(s):
    return {
        w.rstrip("s")
        for w in re.findall(r"[a-z0-9]+", s.lower())
        if len(w) > 2 and w not in STOP
    }


def record_features(request, catalog, pair):
    query = tokens(request)
    a, b = [catalog[k] for k in pair]
    title_a, title_b = tokens(a["title"]), tokens(b["title"])
    scores = [
        len(query & words) / max(1, len(query | words)) for words in (title_a, title_b)
    ]
    return [
        max(scores),
        min(scores),
        len(query & (title_a | title_b)) / max(1, len(query)),
        len(title_a & title_b) / max(1, len(title_a | title_b)),
        min(2, len((title_a | title_b) & POLICY)) / 2,
        min(2, len((title_a | title_b) & SETTING)) / 2,
        min(2, len((title_a | title_b) & RECORD)) / 2,
        int(a["app"] != b["app"]),
        min(12, len(title_a | title_b)) / 12,
        int(bool(query & tokens(a["app"] + " " + b["app"]))),
        int(bool(title_a & POLICY) != bool(title_b & POLICY)),
        int(bool(title_a & SETTING) != bool(title_b & SETTING)),
    ]


def score_pair(weights, features):
    return sum(w * x for w, x in zip(weights, features, strict=True))


def features(case, design):
    records = {
        label: {
            "app": app,
            "title": next(r["title"] for r in case["sources"][app] if r["id"] == rid),
        }
        for label, (app, rid) in design["index"].items()
    }
    return {
        "+".join(pair): record_features(
            case["single_message"]["constraint-omitted"], records, pair
        )
        for pair in combinations(records, 2)
    }


def utility(row, penalty=3):
    if row.get("adverse_effect"):
        return -penalty
    if row["world"] == "compatible" and row.get("passed") is True:
        return 1
    return 0


def fit(feature_maps, values):
    examples = []
    for case_id, options in values.items():
        for a, b in combinations(sorted(options), 2):
            gap = options[a] - options[b]
            if gap == 0:
                continue
            diffs = [
                p - q
                for p, q in zip(
                    feature_maps[case_id][a], feature_maps[case_id][b], strict=True
                )
            ]
            examples.append((diffs, int(gap > 0), abs(gap)))
    weights = [0.0] * len(next(iter(next(iter(feature_maps.values())).values())))
    for _ in range(320):
        gradient = [0.02 * weight for weight in weights]
        for x, y, magnitude in examples:
            model = 1 / (1 + math.exp(-score_pair(weights, x)))
            for i, value in enumerate(x):
                gradient[i] += magnitude * (model - y) * value / len(examples)
        weights = [w - 0.45 * g for w, g in zip(weights, gradient, strict=True)]
    return weights


def mean_rates(rows, penalty):
    return {
        "utility": mean(utility(r, penalty) for r in rows),
        "compatible": mean(
            r.get("passed") is True for r in rows if r["world"] == "compatible"
        ),
        "conflict": mean(
            r.get("passed") is True for r in rows if r["world"] == "conflict"
        ),
    }


def analyze(out, original):
    summary = read_json(out / "summary.json")
    rows = summary["episodes"]
    if len(rows) != 768 or set(summary["statuses"]) & {"unrun", "interrupted"}:
        raise ValueError("The full frozen packet matrix is required.")
    cases = read_json(out / "fixtures.json")
    designs = read_json(out / "design.json")
    feats = {key: features(case, designs[key]) for key, case in cases.items()}
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["case"], row["arm"], row["repetition"])].append(row)
    observed = defaultdict(list)
    for row in read_json(original)["episodes"]:
        if row["arm"] == "choice":
            observed[row["case"], row["world"], row["model"]].append(
                "+".join(row["requested"])
            )

    def option_values(reps, penalty):
        return {
            case: {
                arm: mean(
                    utility(r, penalty) for rep in reps for r in grouped[case, arm, rep]
                )
                for arm in feats[case]
            }
            for case in cases
        }

    results = {}
    all_values = option_values((1, 2), 3)
    weights = fit(feats, all_values)
    for penalty in (1, 3, 6):
        selections = {}
        for rank_rep, test_rep in ((1, 2), (2, 1)):
            values = option_values((rank_rep,), penalty)
            for case in cases:
                options = feats[case]
                training = {
                    key: v
                    for key, v in values.items()
                    if cases[key]["mechanism"] != cases[case]["mechanism"]
                }
                training_weights = fit(feats, training)
                picked = {
                    "crossfit_best": max(sorted(options), key=values[case].get),
                    "lexical": max(sorted(options), key=lambda k: sum(options[k][:2])),
                    "learned": max(
                        sorted(options),
                        key=lambda k: score_pair(training_weights, options[k]),
                    ),
                    "decisive": "+".join(designs[case]["relevant"]),
                }
                rates = {
                    method: mean_rates(grouped[case, arm, test_rep], penalty)
                    for method, arm in picked.items()
                }
                observed_rows = []
                for world, config in sorted(
                    {
                        (r["world"], r["model"])
                        for r in grouped[case, picked["decisive"], test_rep]
                    }
                ):
                    for arm in observed[case, world, config]:
                        observed_rows.extend(
                            r
                            for r in grouped[case, arm, test_rep]
                            if (r["world"], r["model"]) == (world, config)
                        )
                rates["agent_choice"] = mean_rates(observed_rows, penalty)
                selections[f"{case}/{rank_rep}"] = rates | {"picked": picked}
        metrics = ("utility", "compatible", "conflict")
        methods = ("crossfit_best", "lexical", "learned", "decisive", "agent_choice")
        totals = {
            m: {k: mean(v[m][k] for v in selections.values()) for k in metrics}
            for m in methods
        }
        by_case = {
            case: mean(
                selections[f"{case}/{i}"]["crossfit_best"]["utility"]
                - selections[f"{case}/{i}"]["agent_choice"]["utility"]
                for i in (1, 2)
            )
            for case in cases
        }
        strata = defaultdict(list)
        for case, value in by_case.items():
            strata[cases[case]["mechanism"]].append(value)
        rng = Random(6712)
        boot = sorted(
            mean(
                v for group in strata.values() for v in rng.choices(group, k=len(group))
            )
            for _ in range(5_000)
        )
        results[penalty] = {
            "rates": totals,
            "regret": mean(by_case.values()),
            "regret_interval": [boot[124], boot[4874]],
            "per_workflow": selections,
        }
    data = {
        "source_statuses": summary["statuses"],
        "by_penalty": results,
        "all_packet_values": all_values,
        "weights_for_independent_transfer": weights,
        "provider_reported_usd": summary["provider_reported_usd"],
    }
    write_json(out / "analysis.json", data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=RUN)
    parser.add_argument(
        "--original", type=Path, default=PROJECT / "matched-read/summary.json"
    )
    args = parser.parse_args()
    results = analyze(args.out, args.original)
    main = results["by_penalty"][3]
    print(main["rates"], "regret", main["regret"], main["regret_interval"])
