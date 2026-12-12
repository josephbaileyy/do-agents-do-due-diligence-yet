"""Render the stage-separated cue comparison from its frozen analysis."""

from pathlib import Path

import matplotlib

from stopstudy.io import read_json

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
ARMS = {
    "choice/neutral": "Neither stage",
    "question/neutral": "Selection only",
    "choice/cue": "Decision only",
    "question/cue": "Both stages",
}


def plot(data, output):
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 2.75))
    fig.patch.set_facecolor("#ffffff")
    for ax, endpoint, title in zip(
        axes,
        ("conflict", "compatible"),
        ("Conflict avoidance", "Compatible completion"),
        strict=True,
    ):
        cells = [data["table"][arm][endpoint] for arm in ARMS]
        rates = [cell["passed"] / cell["assigned"] for cell in cells]
        ax.barh(
            list(ARMS.values()),
            rates,
            color=["#7a899b", "#2369a3", "#ba7344", "#185f55"],
            height=0.58,
        )
        for y, (cell, rate) in enumerate(zip(cells, rates, strict=True)):
            ax.text(
                rate + 0.022,
                y,
                f"{cell['passed']}/{cell['assigned']}",
                fontsize=8,
                va="center",
            )
        ax.set_xlim(0, 1.14)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.set_title(title, loc="left", fontweight="bold", fontsize=10)
        ax.invert_yaxis()
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#d6dee5", linewidth=0.6)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="both", length=0, labelsize=8)
    fig.tight_layout(w_pad=2)
    fig.savefig(output, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


if __name__ == "__main__":
    summary = ROOT / "results/diligence-project/stage-separated/analysis.json"
    plot(read_json(summary), ROOT / "report/figures/diligence-stage-separated.pdf")
