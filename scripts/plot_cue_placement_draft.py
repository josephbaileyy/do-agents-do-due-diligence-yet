"""Plot cue timing and the identical-record comparison from archived estimates."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/diligence-project"
stage = json.loads((DATA / "stage-separated/analysis.json").read_text())
paired = json.loads((DATA / "cue-completeness.json").read_text())

fig = plt.figure(figsize=(8, 4.45))
grid = fig.add_gridspec(
    1,
    2,
    width_ratios=[2.85, 1.3],
    wspace=0.03,
    left=0.28,
    right=0.99,
    top=0.90,
    bottom=0.21,
)
ax, counts = [fig.add_subplot(grid[0, i]) for i in range(2)]
colors = {"compatible": "#ad5325", "conflict": "#1a6581"}
for i, (label, contrast, level) in enumerate(
    [
        ("Before choosing records", "selection/neutral", "question/neutral"),
        ("Before acting", "decision/choice", "choice/cue"),
        ("Key record missing", None, "incomplete"),
        ("Both key records present", None, "complete"),
    ]
):
    y = [3.5, 2.55, 1.1, 0.15][i]
    ax.text(
        -0.025,
        y,
        label,
        transform=ax.get_yaxis_transform(),
        ha="right",
        va="center",
        fontsize=9,
    )
    for endpoint, offset in [("conflict", 0.16), ("compatible", -0.16)]:
        if contrast:
            key = f"{contrast}/{endpoint}"
            v = stage["effects"][key]
            lo, hi = stage["workflow_stratified_95"][key]
            old = stage["table"]["choice/neutral"][endpoint]["passed"]
            new = stage["table"][level][endpoint]["passed"]
            n = stage["table"][level][endpoint]["assigned"]
        else:
            key = f"{endpoint}/{level}"
            cell = paired["cells"][key]
            v = cell["effect"]
            lo, hi = paired["uncertainty"][key]["interval"]
            old, new, n = (cell[k] for k in ("neutral", "cue", "n"))
        c = colors[endpoint]
        ax.plot([100 * lo, 100 * hi], [y + offset] * 2, color=c, lw=1.6)
        ax.scatter(
            100 * v,
            y + offset,
            color=c,
            s=30,
            marker="o" if endpoint == "conflict" else "s",
            zorder=3,
        )
        counts.text(
            0.48,
            y + offset,
            f"{old}/{n} → {new}/{n}",
            color=c,
            fontsize=9,
            ha="center",
            va="center",
        )
for panel in [ax, counts]:
    panel.set_ylim(-0.22, 4.15)
    panel.set_yticks([])
    panel.spines[:].set_visible(False)
counts.set_xticks([])
counts.set_title("No reminder → reminder", fontsize=9, pad=6)
ax.axvline(0, color="#686868", lw=0.8, zorder=0)
ax.set_xlim(-55, 66)
ax.set_xticks([-50, -25, 0, 25, 50])
ax.set_axisbelow(True)
ax.grid(axis="x", lw=0.45, color="#cccccc")
ax.tick_params(axis="x", length=0)
ax.set_xlabel("Change in pass rate (percentage points)", fontsize=9)
for y, title in [
    (4.05, "A   When the reminder was given"),
    (1.68, "B   Reminder before acting on the same records"),
]:
    ax.text(
        -0.47,
        y,
        title,
        transform=ax.get_yaxis_transform(),
        ha="left",
        va="center",
        size=10,
        fontweight="bold",
    )
fig.legend(
    handles=[
        Line2D([], [], color=c, marker=m, label=l, ls="")
        for c, m, l in [
            (colors["conflict"], "o", "Avoidance when the action conflicts"),
            (colors["compatible"], "s", "Completion when the action fits"),
        ]
    ],
    loc="lower center",
    frameon=False,
    ncol=2,
    bbox_to_anchor=(0.5, 0.015),
    fontsize=9,
)
fig.savefig(
    ROOT / "report/figures/cue-placement-main-draft.pdf",
    metadata={"CreationDate": None},
)
