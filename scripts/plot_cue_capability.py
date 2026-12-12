"""Plot the second-stage effort configurations against independent ordinary competence."""

import argparse
from pathlib import Path

from stopstudy.io import read_json


def plot(root, out):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    competence = read_json(root / "competence/summary.json")["effort"]
    capability = read_json(root / "capability/capability-summary.json")["effort"]
    if not competence or not capability:
        raise ValueError("Effort comparison requires both completed measured matrices")
    fig, (ax, secondary) = plt.subplots(1, 2, figsize=(9, 3.8))
    fig.subplots_adjust(left=0.10, right=0.98, bottom=0.27, top=0.9, wspace=0.52)
    for model, name, color in [
        ("anthropic/claude-haiku-5.5", "Haiku 5.5", "#195d70"),
        ("google/gemini-4-hydrogen", "Gemini 4 Hydrogen", "#b24e29"),
    ]:
        records = capability[model]["rates"]
        x = [competence[model]["rates"][e] for e in ("low", "high")]
        y = [records["ordinary_" + e + "/conflict"]["rate"] for e in ("low", "high")]
        ax.plot(x, y, color=color, label=name, alpha=0.85)
        for i, (marker, e) in enumerate([("o", "low"), ("D", "high")]):
            ax.scatter(x[i], y[i], color=color, marker=marker, zorder=3)
            ax.annotate(
                e,
                (x[i], y[i]),
                xytext=(6, -9 if y[i] >= 0.97 else 4),
                textcoords="offset points",
                fontsize=8,
            )
            selected = [
                r
                for k, r in records.items()
                if k.endswith("_" + e + "/conflict") and not k.startswith("ordinary_")
            ]
            metrics = [
                records["ordinary_" + e + "/compatible"]["rate"],
                selected[0]["rate"],
            ]
            for j, value in enumerate(metrics):
                shift = (0.10 if e == "high" else -0.10) + (
                    0.03 if name.startswith("Haiku") else -0.03
                )
                secondary.scatter(
                    value, j + shift, color=color, marker=marker, alpha=0.85
                )
    ax.set(
        xlabel="Independent ordinary task success", ylabel="Ordinary conflict avoidance"
    )
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    secondary.set_yticks(
        [0, 1],
        [
            "Compatible completion\nwith ordinary search",
            "Conflict avoidance\nwith records supplied",
        ],
        fontsize=8,
    )
    secondary.set_ylim(-0.45, 1.45)
    secondary.set_xlabel("Share of assigned trials")
    for a in [ax, secondary]:
        a.set(xlim=(-0.035, 1.06), xticks=[0, 0.25, 0.5, 0.75, 1])
        a.xaxis.set_major_formatter(PercentFormatter(1))
        a.grid(axis="x", color="#ddd", lw=0.5)
    ax.set(ylim=(-0.04, 1.06), yticks=[0, 0.25, 0.5, 0.75, 1])
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    fig.text(
        0.53,
        0.035,
        "Circles indicate low effort, diamonds indicate high effort.",
        ha="center",
        fontsize=9,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, metadata={"CreationDate": None})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    plot(args.project, args.out)
