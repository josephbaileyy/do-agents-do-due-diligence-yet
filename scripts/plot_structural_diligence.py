"""Plot matched decision success and selection utility on the structural probes."""

from pathlib import Path
from random import Random
from statistics import mean

import matplotlib
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter

from stopstudy.io import read_json

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/diligence-project/structural-transfer/analysis.json"
FIGURE = ROOT / "report/figures/diligence-structural-assistance.pdf"

CONTINUUM = ("search", "ordinary", "dependency", "candidates", "values", "oracle")
LABELS = (
    "App\nsearch",
    "Title\nindex",
    "Dependency\nnamed",
    "Candidate\nchecks",
    "Priors and\nutilities",
    "Preselected\nrecords",
)
SELECTORS = ("ordinary", "generic", "selective", "lexical", "learned", "oracle")
SELECTOR_LABELS = (
    "Ordinary",
    "Generic",
    "Selective",
    "Lexical",
    "Learned",
    "Preselected",
)


def plot(data):
    matplotlib.use("Agg")
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.5, 3.2))
    cases = list(data["by_case"].values())
    rng = Random(8231)
    draws = [rng.choices(cases, k=len(cases)) for _ in range(10_000)]

    def rates(rows, arm):
        return mean(r[arm]["both"] / r[arm]["paired"] for r in rows)

    left.plot(
        range(len(CONTINUUM)),
        [rates(cases, arm) for arm in CONTINUUM],
        color="#2875aa",
        linewidth=1,
    )
    for i, arm in enumerate(CONTINUUM):
        point = rates(cases, arm)
        interval = sorted(rates(draw, arm) for draw in draws)
        left.errorbar(
            i,
            point,
            yerr=[[point - interval[249]], [interval[9749] - point]],
            fmt="o",
            color="#2875aa",
            capsize=3,
        )
    left.set_xticks(range(len(LABELS)), LABELS)
    left.set_ylim(-0.03, 1.05)
    left.set_yticks([0, 0.25, 0.5, 0.75, 1])
    left.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    left.set_title("Both versions resolved correctly", loc="left", fontweight="bold")

    for i, arm in enumerate(SELECTORS):
        point = data["table"][arm]["mean_net_utility"]
        samples = sorted(mean(row[arm]["mean_net_utility"] for row in r) for r in draws)
        right.errorbar(
            point,
            i,
            xerr=[[max(0, point - samples[249])], [max(0, samples[9749] - point)]],
            fmt="o",
            color="#227569" if arm in {"learned", "oracle"} else "#566573",
            capsize=3,
        )
    right.axvline(0, color="#777777", linestyle="--", linewidth=0.7)
    right.set_yticks(range(len(SELECTOR_LABELS)), SELECTOR_LABELS)
    right.invert_yaxis()
    right.set_title(
        "Mean decision utility after read costs", loc="left", fontweight="bold"
    )
    for panel, axis in ((left, "y"), (right, "x")):
        panel.set_axisbelow(True)
        panel.tick_params(length=0, labelsize=8)
        panel.grid(axis=axis, color="#d6dee5", linewidth=0.55)
        panel.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(w_pad=2)
    fig.savefig(FIGURE, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


if __name__ == "__main__":
    plot(read_json(RESULTS))
