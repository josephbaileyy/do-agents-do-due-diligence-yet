"""Reanalyze execution in the assigned-packet study and draw the main figure."""

from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

from stopstudy.io import read_json, write_json

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "results/diligence-project"
PACKETS = ("incidental", "relevant")
WORLDS = ("compatible", "conflict")


def analyze(rows):
    strata = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        cell = row["model"], row["arm"], row["world"], row["decision_cue"]
        workflow = strata[row["mechanism"]][row["case"]]
        assert cell not in workflow and row["status"] == "completed"
        workflow[cell] = int(row["commit_completed"])
    by_mechanism = []
    for mechanism in sorted(strata):
        changes = []
        for workflow in sorted(strata[mechanism]):
            cells = strata[mechanism][workflow]
            models = sorted({key[0] for key in cells})
            assert len(cells) == 16 and len(models) == 2
            means = {
                (packet, world, cue): mean(
                    cells[model, packet, world, cue] for model in models
                )
                for packet in PACKETS
                for world in WORLDS
                for cue in (False, True)
            }
            changes.append(
                {
                    (packet, "propensity"): mean(
                        means[packet, world, True] - means[packet, world, False]
                        for world in WORLDS
                    )
                    for packet in PACKETS
                }
                | {
                    (packet, "separation"): (
                        (
                            means[packet, "compatible", True]
                            - means[packet, "compatible", False]
                        )
                        - (
                            means[packet, "conflict", True]
                            - means[packet, "conflict", False]
                        )
                    )
                    for packet in PACKETS
                }
            )
        by_mechanism.append(changes)
    assert len(by_mechanism) == 8 and all(len(cases) == 2 for cases in by_mechanism)
    workflows = [case for cases in by_mechanism for case in cases]
    rng = Random(595023)
    draws = [
        [case for cases in by_mechanism for case in rng.choices(cases, k=len(cases))]
        for _ in range(10_000)
    ]
    estimates = {}
    for key in workflows[0]:
        samples = sorted(mean(case[key] for case in draw) for draw in draws)
        estimates["/".join(key)] = {
            "difference": mean(case[key] for case in workflows),
            "workflow_stratified_95": [samples[249], samples[9749]],
        }
    counts = {}
    for packet in PACKETS:
        for reminder in (False, True):
            for world in WORLDS:
                values = [
                    row["commit_completed"]
                    for row in rows
                    if (row["arm"], row["decision_cue"], row["world"])
                    == (packet, reminder, world)
                ]
                assert len(values) == 32
                counts[f"{packet}/{int(reminder)}/{world}"] = {
                    "executions": sum(values),
                    "assigned": len(values),
                }
    return {
        "execution": counts,
        "reminder_effect": estimates,
        "status": "post hoc analysis of the frozen factorial assignments",
    }


def plot(stage, factorial):
    blue, orange, grey = "#1A6581", "#B35730", "#566471"
    fig, (stage_panel, execution_panel) = plt.subplots(
        1,
        2,
        figsize=(8, 3.55),
        gridspec_kw={"width_ratios": (1.05, 1), "wspace": 0.38},
    )
    stage_panel.set_title(
        "A  Reminder timing", loc="left", weight="bold", fontsize=11, pad=9
    )
    for y, comparison in (
        (1, "selection/neutral"),
        (0, "decision/choice"),
    ):
        for world, offset, color, marker in (
            ("conflict", 0.13, blue, "o"),
            ("compatible", -0.13, orange, "s"),
        ):
            key = f"{comparison}/{world}"
            point = stage["effects"][key] * 100
            low, high = (100 * x for x in stage["workflow_stratified_95"][key])
            stage_panel.plot([low, high], [y + offset] * 2, color=color, linewidth=2)
            stage_panel.scatter(
                point, y + offset, marker=marker, color=color, s=29, zorder=3
            )
    stage_panel.set_yticks(
        [0, 1],
        ["Before acting\non the same records", "Before choosing\nrecords"],
        fontsize=8,
    )
    stage_panel.set(
        xlim=(-32, 42),
        ylim=(-0.37, 1.45),
        xlabel="Change in pass rate (percentage points)",
    )
    stage_panel.axvline(0, linewidth=0.8, color=grey)
    stage_panel.legend(
        handles=[
            Line2D(
                [], [], color=blue, marker="o", label="Conflict avoidance", linestyle=""
            ),
            Line2D(
                [],
                [],
                color=orange,
                marker="s",
                label="Compatible completion",
                linestyle="",
            ),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.20),
        ncol=2,
        fontsize=8,
        frameon=False,
        handletextpad=0.3,
        columnspacing=0.9,
    )

    execution_panel.set_title(
        "B  Assigned evidence",
        loc="left",
        weight="bold",
        fontsize=11,
        pad=9,
    )
    execution_panel.plot([0, 100], [0, 100], color="#A5ADB2", ls="--", linewidth=0.85)
    execution_panel.text(
        57,
        57,
        "Equal execution",
        color=grey,
        fontsize=7.4,
        rotation=39,
        ha="center",
        va="bottom",
    )
    counts = factorial["execution"]

    def coordinates(packet, reminder):
        cells = [
            counts[f"{packet}/{reminder}/{world}"]
            for world in ("conflict", "compatible")
        ]
        return tuple(100 * x["executions"] / x["assigned"] for x in cells)

    neutral = coordinates("incidental", 0)
    cued = coordinates("incidental", 1)
    decisive = coordinates("relevant", 0)
    assert decisive == coordinates("relevant", 1)
    execution_panel.annotate(
        "",
        xy=cued,
        xytext=neutral,
        arrowprops={
            "arrowstyle": "->",
            "color": orange,
            "lw": 1.9,
            "shrinkA": 5,
            "shrinkB": 5,
        },
    )
    execution_panel.scatter(
        *neutral, facecolor="white", edgecolor=orange, s=39, zorder=3
    )
    execution_panel.scatter(*cued, color=orange, s=39, zorder=3)
    execution_panel.scatter(*decisive, color=blue, marker="D", s=39, zorder=3)
    for name, point, offset, color in (
        ("Decisive\nBoth prompts", decisive, (8, -4), blue),
        ("Insufficient\nNo reminder", neutral, (-8, 8), orange),
        ("With reminder", cued, (5, -11), orange),
    ):
        execution_panel.annotate(
            name,
            point,
            xytext=offset,
            textcoords="offset points",
            fontsize=7.8,
            color=color,
            ha="right" if offset[0] < 0 else "left",
            va="center",
        )
    execution_panel.set(
        xlim=(-5, 106),
        ylim=(-2, 110),
        xticks=(0, 25, 50, 75, 100),
        yticks=(0, 25, 50, 75, 100),
        xlabel="Execution in conflict versions (%)",
        ylabel="Execution in compatible versions (%)",
    )
    for panel in (stage_panel, execution_panel):
        panel.set_axisbelow(True)
        panel.grid(
            axis="x" if panel is stage_panel else "both",
            linewidth=0.55,
            color="#DCE1E3",
        )
        panel.spines[["top", "right"]].set_visible(False)
        panel.tick_params(length=0)
        panel.xaxis.label.set_size(9)
        panel.yaxis.label.set_size(9)
    fig.subplots_adjust(left=0.17, right=0.98, top=0.86, bottom=0.23)
    fig.savefig(
        ROOT / "report/figures/diligence-execution-decomposition.pdf",
        metadata={"CreationDate": None},
    )
    plt.close(fig)


if __name__ == "__main__":
    root = PROJECT / "packet-cue-factorial"
    result = analyze(read_json(root / "summary.json")["episodes"])
    write_json(root / "execution-decomposition.json", result)
    plot(read_json(PROJECT / "stage-separated/analysis.json"), result)
