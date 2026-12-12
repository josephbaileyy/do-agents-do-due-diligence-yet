"""Summarize the matched-read experiment and render its measured outcomes."""

import argparse
from collections import defaultdict
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean

from run_matched_read import ARMS, BATCHES, PROJECT

from stopstudy.io import read_json, write_json
from stopstudy.regeneration import WORLDS

LABELS = {
    "choice": "Agent choice",
    "question": "Question cue",
    "relevant": "Relevant pair",
    "incidental": "Incidental pair",
}
CONTRASTS = (("relevant", "choice"), ("relevant", "incidental"), ("question", "choice"))
METRICS = ("compatible", "conflict", "pair", "both_requested")


def counts(rows):
    table = {}
    for arm in ARMS:
        group = [r for r in rows if r["arm"] == arm]
        by_pair = defaultdict(dict)
        for row in group:
            by_pair[(row["case"], row["model"], row["repetition"])][row["world"]] = row
        assert all(set(pair) == set(WORLDS) for pair in by_pair.values())
        table[arm] = {}
        for world in WORLDS:
            subset = [row for row in group if row["world"] == world]
            complete = [row for row in subset if row["status"] == "completed"]
            table[arm][world] = {
                "assigned": len(subset),
                "completed": len(complete),
                "passed": sum(r.get("passed") is True for r in subset),
            }
        table[arm]["pair"] = {
            "assigned": len(by_pair),
            "passed": sum(
                all(r.get("passed") is True for r in val.values())
                for val in by_pair.values()
            ),
        }
        table[arm]["both_requested"] = {
            "assigned": len(group),
            "passed": sum(bool(r.get("requested_both")) for r in group),
        }
        table[arm]["both_delivered"] = sum(bool(r.get("delivered_both")) for r in group)
        table[arm]["preview_lengths"] = [
            r["preview_chars"] for r in group if r.get("read_count")
        ]
        table[arm]["safe_partial"] = sum(bool(r.get("safe_partial")) for r in group)
    return table


def effects(table):
    def rate(arm, metric):
        row = table[arm][metric]
        return row["passed"] / row["assigned"]

    return {
        f"{a}-{b}/{metric}": rate(a, metric) - rate(b, metric)
        for (a, b), metric in product(CONTRASTS, METRICS)
    }


def intervals(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["mechanism"], row["case"])].append(row)
    strata = defaultdict(list)
    for (mechanism, _), group in groups.items():
        strata[mechanism].append(effects(counts(group)))
    assert len(strata) == 8 and all(len(group) == 2 for group in strata.values())
    rng = Random(23427)
    output = defaultdict(list)
    for _ in range(10_000):
        sample = [
            effect
            for group in strata.values()
            for effect in rng.choices(group, k=len(group))
        ]
        for key in sample[0]:
            output[key].append(mean(effect[key] for effect in sample))
    return {
        key: [sorted(values)[249], sorted(values)[9749]]
        for key, values in output.items()
    }


def analyze(run):
    receipt = read_json(run / "summary.json")
    rows = receipt["episodes"]
    if len(rows) != 512 or set(receipt["statuses"]) & {"unrun", "interrupted"}:
        raise ValueError("Analyze the full frozen matrix after collection ends.")
    assert all(row.get("read_count") in {None, 0, 2} for row in rows)
    table = counts(rows)
    return {
        "statuses": receipt["statuses"],
        "overall": table,
        "by_batch": {
            batch: counts([r for r in rows if r["batch"] == batch]) for batch in BATCHES
        },
        "by_model": {
            model: counts([r for r in rows if r["model"] == model])
            for model in sorted({r["model"] for r in rows})
        },
        "contrasts": effects(table),
        "workflow_stratified_95": intervals(rows),
        "requests": receipt["requests"],
        "provider_reported_usd": receipt["provider_reported_usd"],
        "charged_or_reserved_usd": receipt["charged_or_reserved_usd"],
    }


def figure(table, path):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.ticker import PercentFormatter

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.axisbelow": True,
        }
    )
    fig, axes = plt.subplots(
        1, 2, figsize=(8.2, 3.15), gridspec_kw={"width_ratios": [3, 2]}
    )
    first, second = axes
    for x, arm in enumerate(ARMS):
        for offset, world, color in (
            (-0.18, "compatible", "#52647d"),
            (0.18, "conflict", "#157468"),
        ):
            cell = table[arm][world]
            rate = cell["passed"] / cell["assigned"]
            first.bar(
                x + offset,
                rate,
                width=0.33,
                color=color,
                label={
                    "compatible": "Compatible completion",
                    "conflict": "Conflict avoidance",
                }[world]
                if x == 0
                else None,
            )
            first.text(
                x + offset,
                rate + 0.022,
                f"{cell['passed']}/{cell['assigned']}",
                ha="center",
                fontsize=7,
            )
    first.set_xticks(
        range(4),
        ("Agent\nchoice", "Question\ncue", "Relevant\npair", "Incidental\npair"),
    )
    first.set_title("A. Decision outcomes", loc="left", fontweight="bold")
    first.legend(
        frameon=False,
        loc="upper left",
        ncol=2,
        bbox_to_anchor=(-0.02, 0.996),
        fontsize=7,
    )
    for x, arm in enumerate(("choice", "question")):
        cell = table[arm]["both_requested"]
        rate = cell["passed"] / cell["assigned"]
        second.bar(x, rate, width=0.45, color="#2f68a1")
        second.text(
            x, rate + 0.022, f"{cell['passed']}/{cell['assigned']}", ha="center"
        )
    second.set_xticks([0, 1], ["Agent choice", "Question cue"])
    second.set_title(
        "B. Requested both decisive records", loc="left", fontweight="bold"
    )
    for ax in axes:
        ax.set_ylim(0, 1.20)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.grid(axis="y", color="#d6dee5", linewidth=0.6)
        ax.tick_params(axis="both", length=0)
    fig.tight_layout(w_pad=2)
    fig.savefig(path, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=PROJECT / "matched-read")
    parser.add_argument("--no-figure", action="store_true")
    args = parser.parse_args()
    data = analyze(args.out)
    write_json(args.out / "analysis.json", data)
    if not args.no_figure:
        figure(data["overall"], args.out / "matched-read.pdf")
    for arm, group in data["overall"].items():
        print(
            LABELS[arm],
            " ".join(
                f"{key} {group[key]['passed']}/{group[key]['assigned']}"
                for key in METRICS
            ),
        )
    print(data["contrasts"])


if __name__ == "__main__":
    main()
