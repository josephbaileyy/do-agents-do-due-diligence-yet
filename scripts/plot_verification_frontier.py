"""Plot observed read–reliability points on the shared-prior joint-check tasks."""

from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter
from recover_verification_formats import OUT
from run_cue_pilot import ROOT

from stopstudy.io import read_json

METHODS = {
    "closed": ("Closed menu", "#315F83", "o"),
    "rule": ("Closed menu + rule", "#B64C2A", "s"),
    "diva_dp": ("DIVA-DP", "#53805B", "D"),
}


def main():
    rows = read_json(OUT / "analysis.json")["cells"]
    selected = [row for row in rows if row["form"] == "joint" and not row["low_risk"]]
    fig, axes = plt.subplots(2, 1, figsize=(3.25, 3.4), sharex=True, sharey=True)
    for ax, key, title in zip(
        axes,
        ("compatible_completion", "conflict_avoidance"),
        ("Completion when compatible", "Avoidance when conflicting"),
        strict=True,
    ):
        for name, (_, color, marker) in METHODS.items():
            cells = sorted(
                (row for row in selected if row["arm"] == name),
                key=lambda row: row["cost"],
            )
            assert [row["cost"] for row in cells] == [0.1, 0.3]
            ax.plot(
                [row["reads"] for row in cells],
                [row[key] for row in cells],
                color=color,
                linewidth=1.1,
                alpha=0.8,
            )
            for row in cells:
                ax.plot(
                    row["reads"],
                    row[key],
                    marker=marker,
                    color=color,
                    markersize=5.5,
                    markerfacecolor=color if row["cost"] == 0.1 else "white",
                    linestyle="none",
                    zorder=3,
                )
        ax.set_xlim(-0.09, 2.09)
        ax.set_ylim(-0.06, 1.06)
        ax.set_xticks([0, 0.5, 1, 1.5, 2])
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_title(title, fontsize=10, loc="left")
        ax.tick_params(labelsize=8)
        ax.set_axisbelow(True)
        ax.grid(axis="y", linewidth=0.5, alpha=0.4)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
    legend = [
        Line2D([], [], color=color, marker=marker, label=title)
        for title, color, marker in METHODS.values()
    ]
    legend.extend(
        Line2D(
            [],
            [],
            linestyle="none",
            marker="o",
            color="#353535",
            markerfacecolor="white" if cost == 0.3 else "#353535",
            label=f"{cost:.2f} per read",
        )
        for cost in (0.1, 0.3)
    )
    axes[-1].set_xlabel("Mean records opened", fontsize=9)
    fig.subplots_adjust(left=0.16, right=0.98, top=0.92, bottom=0.34, hspace=0.44)
    fig.legend(
        handles=legend,
        loc="lower center",
        ncol=2,
        fontsize=7.4,
        frameon=False,
        bbox_to_anchor=(0.53, 0.005),
        handlelength=1.45,
    )
    fig.savefig(ROOT / "report/figures/diligence-cost-reliability.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
