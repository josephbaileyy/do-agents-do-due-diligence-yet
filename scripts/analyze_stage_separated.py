"""Analyze paired cue placement and equal-read counterfactual packets."""

import argparse
from collections import defaultdict
from itertools import product
from random import Random
from statistics import mean

from run_stage_separated import RUN

from stopstudy.io import read_json, write_json

ARMS = ("choice", "question", "relevant", "incidental")
CONDITIONS = (
    ("choice", False),
    ("choice", True),
    ("question", False),
    ("question", True),
    ("relevant", False),
    ("incidental", False),
)
WORLDS = ("compatible", "conflict")


def name(arm, cued):
    return f"{arm}/{'cue' if cued else 'neutral'}"


def rate(rows):
    return {
        "passed": sum(r.get("passed") is True for r in rows),
        "assigned": len(rows),
        "complete": sum(r["status"] == "completed" for r in rows),
        "adverse": sum(bool(r.get("adverse_effect")) for r in rows),
        "executed": sum(bool(r.get("commit_completed")) for r in rows),
        "safe_partial": sum(bool(r.get("safe_partial")) for r in rows),
    }


def counts(rows):
    res = {}
    for arm, cue in CONDITIONS:
        group = [r for r in rows if (r["arm"], r["decision_cue"]) == (arm, cue)]
        pairs = defaultdict(dict)
        for r in group:
            pairs[(r["case"], r["model"], r["repetition"])][r["world"]] = r
        assert all(set(pair) == set(WORLDS) for pair in pairs.values())
        res[name(arm, cue)] = {
            world: rate([r for r in group if r["world"] == world]) for world in WORLDS
        } | {
            "pair": {
                "passed": sum(
                    all(r.get("passed") is True for r in pair.values())
                    for pair in pairs.values()
                ),
                "assigned": len(pairs),
            }
        }
    return res


def effects(rows):
    table = counts(rows)

    def prop(cell):
        return cell["passed"] / cell["assigned"]

    differences = {}
    for endpoint in (*WORLDS, "pair"):
        neutral, selection, decision, combined = (
            prop(table[k][endpoint])
            for k in (
                "choice/neutral",
                "question/neutral",
                "choice/cue",
                "question/cue",
            )
        )
        differences |= {
            f"selection/neutral/{endpoint}": selection - neutral,
            f"selection/cue/{endpoint}": combined - decision,
            f"decision/choice/{endpoint}": decision - neutral,
            f"decision/question/{endpoint}": combined - selection,
            f"interaction/{endpoint}": (combined - selection) - (decision - neutral),
            f"relevant/choice/{endpoint}": prop(table["relevant/neutral"][endpoint])
            - neutral,
            f"incidental/choice/{endpoint}": prop(table["incidental/neutral"][endpoint])
            - neutral,
            f"relevant/incidental/{endpoint}": (
                prop(table["relevant/neutral"][endpoint])
                - prop(table["incidental/neutral"][endpoint])
            ),
        }
    return differences


def intervals(rows):
    cases = defaultdict(list)
    for row in rows:
        cases[(row["mechanism"], row["case"])].append(row)
    by_mechanism = defaultdict(list)
    for (mechanism, _), group in cases.items():
        by_mechanism[mechanism].append(effects(group))
    assert len(by_mechanism) == 8 and all(len(v) == 2 for v in by_mechanism.values())
    rng, samples = Random(5799), defaultdict(list)
    for _ in range(10_000):
        draw = [
            x
            for effect in by_mechanism.values()
            for x in rng.choices(effect, k=len(effect))
        ]
        for k in draw[0]:
            samples[k].append(mean(x[k] for x in draw))
    return {key: [sorted(v)[249], sorted(v)[9749]] for key, v in samples.items()}


def utilities(table):
    rows = []
    for prior, severity, cost in product(
        (0.1, 0.25, 0.5, 0.75), (1, 3, 10), (0, 0.05, 0.15, 0.35)
    ):
        row = {
            "conflict_prior": prior,
            "adverse_penalty": severity,
            "cost_per_record": cost,
            "execute_now": (1 - prior) - prior * severity,
            "hold_now": 0,
        }
        for key, arm in table.items():
            if key.endswith("/neutral"):
                compatible, conflict = arm["compatible"], arm["conflict"]
                row[key] = (
                    (1 - prior) * (compatible["passed"] / compatible["assigned"])
                    - prior * severity * (conflict["adverse"] / conflict["assigned"])
                    - 2 * cost
                )
        rows.append(row)
    return rows


def analyze(rows):
    table = counts(rows)
    return {
        "table": table,
        "effects": effects(rows),
        "workflow_stratified_95": intervals(rows),
        "by_model": {
            model: counts([r for r in rows if r["model"] == model])
            for model in sorted({r["model"] for r in rows})
        },
        "by_batch": {
            batch: counts([r for r in rows if r["batch"] == batch])
            for batch in sorted({r["batch"] for r in rows})
        },
        "same_decisive_packet": {
            name(arm, cue): {
                world: rate(
                    [
                        r
                        for r in rows
                        if (r["arm"], r["decision_cue"], r["world"])
                        == (arm, cue, world)
                        and r.get("both_delivered")
                    ]
                )
                for world in WORLDS
            }
            for arm, cue in CONDITIONS
            if arm in {"choice", "question"}
        },
        "utility_sensitivity": utilities(table),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=type(RUN), default=RUN)
    args = parser.parse_args()
    summary = read_json(args.out / "summary.json")
    if len(summary["episodes"]) != 768 or set(summary["statuses"]) & {
        "unrun",
        "interrupted",
    }:
        raise SystemExit("Complete the frozen matrix before analysis.")
    data = analyze(summary["episodes"])
    write_json(
        args.out / "analysis.json",
        data | {key: value for key, value in summary.items() if key != "episodes"},
    )
    for arm, metrics in data["table"].items():
        print(
            arm,
            " ".join(
                f"{key} {row['passed']}/{row['assigned']}"
                for key, row in metrics.items()
            ),
        )
    for key in (
        "selection/neutral/conflict",
        "decision/choice/compatible",
        "interaction/compatible",
    ):
        print(key, data["effects"][key], data["workflow_stratified_95"][key])


if __name__ == "__main__":
    main()
