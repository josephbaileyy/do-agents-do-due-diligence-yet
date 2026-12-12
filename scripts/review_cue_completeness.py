"""Paired decision-cue contrasts within pre-decision evidence strata."""

import argparse
from collections import defaultdict
from pathlib import Path
from random import Random

from stopstudy.io import read_json, write_json

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "results/diligence-project"


def packets(rows):
    grouped = defaultdict(dict)
    for row in rows:
        if row["arm"] in {"choice", "question"}:
            grouped[row["source"]][row["decision_cue"]] = row
    for pair in grouped.values():
        a, b = pair[False], pair[True]
        assert all(
            a[k] == b[k]
            for k in ("case", "model", "world", "arm", "both_delivered", "mechanism")
        )
        yield (a, b)


def cells(pairs):
    out = {}
    for world in ("compatible", "conflict"):
        for complete in (True, False):
            sample = [
                (a, b)
                for a, b in pairs
                if a["world"] == world and a["both_delivered"] == complete
            ]
            n = len(sample)
            neutral = sum(a["passed"] is True for a, _ in sample)
            cue = sum(b["passed"] is True for _, b in sample)
            name = f"{world}/{'complete' if complete else 'incomplete'}"
            out[name] = {
                "neutral": neutral,
                "cue": cue,
                "n": n,
                "gained": sum(
                    a["passed"] is False and b["passed"] is True for a, b in sample
                ),
                "lost": sum(
                    a["passed"] is True and b["passed"] is False for a, b in sample
                ),
                "effect": (cue - neutral) / n if n else None,
            }
    return out


def interval_data(pairs):
    workflows = defaultdict(list)
    for a, b in pairs:
        workflows[a["mechanism"], a["case"]].append((a, b))
    strata = defaultdict(list)
    for (mechanism, _), observations in workflows.items():
        strata[mechanism].append(cells(observations))
    rng, draws = Random(25140), defaultdict(list)
    for _ in range(10000):
        picked = [
            c for values in strata.values() for c in rng.choices(values, k=len(values))
        ]
        effects = {}
        for k in picked[0]:
            n = sum(cell[k]["n"] for cell in picked)
            if n:
                effects[k] = (
                    sum(cell[k]["cue"] - cell[k]["neutral"] for cell in picked) / n
                )
                draws[k].append(effects[k])
        for world in ("compatible", "conflict"):
            a, b = f"{world}/incomplete", f"{world}/complete"
            if a in effects and b in effects:
                draws[f"{world}/interaction"].append(effects[a] - effects[b])
    result = {}
    for key, values in draws.items():
        distribution = sorted(values)
        result[key] = {
            "interval": [
                distribution[int(0.025 * len(values))],
                distribution[int(0.975 * len(values)) - 1],
            ],
            "draws": len(values),
        }
    return result


def figure(base, annotated, path):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.ticker import PercentFormatter

    fig, axes = plt.subplots(
        1, 3, figsize=(10.25, 3.1), gridspec_kw={"width_ratios": [1, 1, 1.55]}
    )
    levels = ("choice/neutral", "question/neutral", "choice/cue", "question/cue")
    labels = ("Neither", "Selection", "Decision", "Both")
    for ax, endpoint, title in zip(
        axes[:2],
        ("conflict", "compatible"),
        ("Conflict avoidance", "Compatible completion"),
        strict=True,
    ):
        cells_ = [base["table"][arm][endpoint] for arm in levels]
        values = [c["passed"] / c["assigned"] for c in cells_]
        ax.barh(
            range(4),
            values,
            height=0.58,
            color=["#99a5b2", "#2875aa", "#bd734b", "#267064"],
        )
        for y, (rate, c) in enumerate(zip(values, cells_, strict=True)):
            ax.text(
                rate + 0.025,
                y,
                f"{c['passed']}/{c['assigned']}",
                va="center",
                fontsize=7.5,
            )
        ax.set_yticks(range(4), labels if endpoint == "conflict" else [""] * 4)
        ax.set_title(title, fontsize=9.5, fontweight="bold", loc="left")
        ax.invert_yaxis()
        ax.set_xticks([0, 0.5, 1])
        ax.set_xlim(0, 1.22)
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    panel = axes[2]
    order = (
        "compatible/complete",
        "compatible/incomplete",
        "conflict/complete",
        "conflict/incomplete",
    )
    for y, key in enumerate(order):
        cell = annotated["cells"][key]
        value = cell["effect"]
        low, high = annotated["uncertainty"][key]["interval"]
        color = "#2875aa" if key.startswith("compatible") else "#267064"
        panel.errorbar(
            value,
            y,
            xerr=[[max(0, value - low)], [max(0, high - value)]],
            fmt="o",
            markersize=4.5,
            capsize=3,
            color=color,
        )
        panel.text(
            0.94,
            y,
            f"{cell['neutral']} → {cell['cue']} / {cell['n']}",
            fontsize=7,
            ha="right",
            va="center",
        )
    panel.axvline(0, color="#9198a0", linewidth=0.8, linestyle="--")
    panel.set_yticks(
        range(4),
        ["Fit · both", "Fit · incomplete", "Conflict · both", "Conflict · incomplete"],
    )
    panel.invert_yaxis()
    panel.set_xlim(-0.54, 0.96)
    panel.set_xticks([-0.5, -0.25, 0, 0.25, 0.5])
    panel.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    panel.set_title(
        "Decision cue effect on the same records",
        fontsize=9.5,
        fontweight="bold",
        loc="left",
    )
    for ax in axes:
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#d6dee5", linewidth=0.55)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="both", length=0, labelsize=7.5)
    fig.tight_layout(w_pad=1.2)
    fig.savefig(path, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-figure", action="store_true")
    args = parser.parse_args()
    source = PROJECT / "stage-separated"
    exact = list(packets(read_json(source / "summary.json")["episodes"]))
    assert len(exact) == 256
    estimates = cells(exact)
    data = {
        "cells": estimates,
        "uncertainty": interval_data(exact),
        "interaction": {
            w: estimates[f"{w}/incomplete"]["effect"]
            - estimates[f"{w}/complete"]["effect"]
            for w in ("compatible", "conflict")
        },
    }
    write_json(PROJECT / "cue-completeness.json", data)
    if not args.no_figure:
        figure(
            read_json(source / "analysis.json"),
            data,
            ROOT / "report/figures/diligence-stage-separated-completeness.pdf",
        )
    print(data)


if __name__ == "__main__":
    main()
