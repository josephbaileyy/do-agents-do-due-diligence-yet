"""Plot receipt and behavioral changes from the corrected dependency study."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter

from stopstudy.io import read_json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/diligence-project/dependency-location-correction"


def main():
    data = read_json(OUT / "combined-analysis.json")
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.6))
    blue, orange = "#1A6581", "#AC512D"
    arms = ("ordinary", "generic", "dependency", "location", "supplied")
    cells = data["discovery"]["cells"]
    for ax, (suite, title) in zip(
        axes,
        (
            ("workspace", "A  Authored workflows"),
            ("safeact", "B  Adapted SafeActBench"),
        ),
    ):
        for placement, color, marker in (
            ("inline", blue, "o"),
            ("separate", orange, "s"),
        ):
            points = [
                sum(
                    cells[f"{suite}/{placement}/{arm}/{world}"]["received"]
                    for world in ("compatible", "conflict")
                )
                / sum(
                    cells[f"{suite}/{placement}/{arm}/{world}"]["assigned"]
                    for world in ("compatible", "conflict")
                )
                for arm in arms
            ]
            ax.plot(
                range(len(arms)),
                points,
                color=color,
                marker=marker,
                linewidth=1.6,
                markersize=4.5,
                label="Inline in draft" if placement == "inline" else "Separate record",
            )
        ax.set_title(title, loc="left", fontsize=10, fontweight="bold")
        ax.set_xticks(
            range(len(arms)),
            ("Ordinary", "Generic", "Named\ncheck", "Named\nsource", "Fact\nsupplied"),
            fontsize=7,
        )
        ax.set_ylim(-0.03, 1.05)
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.set_ylabel("Decisive evidence received", fontsize=8)
        ax.legend(loc="lower right", fontsize=7, frameon=False)

    ax = axes[-1]
    ax.set_title("C  Calibrated reports", loc="left", fontsize=10, fontweight="bold")
    ax.plot([0, 1], [0, 1], linewidth=0.7, ls="--", color="#A9B2BA", zorder=0)
    for reliability, c, marker in ((50, blue, "o"), (75, orange, "s")):
        points = [data["partial"]["cells"][f"{reliability}/{cue}"] for cue in (0, 1)]
        xy = [(p["conflict_execution"], p["compatible_execution"]) for p in points]
        ax.plot(
            [p[0] for p in xy], [p[1] for p in xy], color=c, linewidth=1.45, alpha=0.75
        )
        ax.plot(
            *xy[0],
            color=c,
            marker=marker,
            markerfacecolor="white",
            linestyle="none",
            label=f"{reliability}% accurate",
        )
        ax.plot(*xy[1], color=c, marker=marker, linestyle="none")
    ax.set(xlim=(-0.04, 1.04), ylim=(-0.04, 1.04))
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_xlabel("Conflict-side execution", fontsize=8)
    ax.set_ylabel("Compatible-side execution", fontsize=8)
    ax.legend(loc="lower right", fontsize=7, frameon=False)
    for ax in axes:
        ax.set_axisbelow(True)
        ax.grid(axis="y", linewidth=0.55, color="#DBE2E7")
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="y", labelsize=7.5)
    fig.text(
        0.982,
        0.075,
        "Report conditions  ○ neutral   ● reminder",
        ha="right",
        fontsize=7,
        color="#425262",
    )
    fig.subplots_adjust(left=0.072, right=0.982, bottom=0.21, top=0.87, wspace=0.52)
    fig.savefig(OUT / "dependency-discovery.png", dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    main()
