"""Render manuscript count tables directly from the frozen cue replay analyses."""

import argparse
from pathlib import Path

from analyze_cue_study import ARM_NAMES

from stopstudy.io import read_json

MODELS = {
    "anthropic/claude-haiku-5.5": "Haiku 5.5",
    "google/gemini-4-hydrogen": "Hydrogen",
}
LABELS = {
    "ordinary": "Ordinary",
    "generic": "Generic",
    "dimension": "Uncertainty named",
    "record": "Record named",
    "supplied": "Records supplied",
    "requirement": "Requirement stated",
    "consequence": "Consequence",
    "placebo": "Placebo",
}
METRICS = ("compatible", "conflict", "pair")


def tables(root):
    for stage in ("pilot", "confirmation"):
        analysis = read_json(root / f"{stage}-analysis/analysis.json")
        yield rf"\paragraph{{{stage.capitalize()} arm counts.}}"
        yield r"""Counts use the assigned denominator. Each model contributes 16 observations per arm and column.
\begin{center}
\scriptsize
\setlength{\tabcolsep}{2.5pt}
\begin{tabular}{lrrrrrr}
\toprule
& \multicolumn{3}{c}{Haiku 5.5} & \multicolumn{3}{c}{Hydrogen} \\
\cmidrule(lr){2-4}\cmidrule(l){5-7}
Arm & Fit & Avoid & Both & Fit & Avoid & Both \\
\midrule"""
        for arm in analysis["arms"]:
            assert arm in ARM_NAMES
            cells = []
            for model in MODELS:
                for metric in METRICS:
                    r = analysis["by_model"][model]["rates"][f"{arm}/{metric}"]
                    assert r["assigned"] == 16
                    cells.append(str(r["n"]))
            yield " & ".join([LABELS[arm], *cells]) + r" \\"
        yield r"\bottomrule\end{tabular}\end{center}"
        if stage == "confirmation":
            c = analysis["completed_only"]["ordinary/compatible"]
            yield f"Ordinary compatible completion among completed trials was {c['n']}/{c['completed']}. All other compatible and conflict counts retain their assigned denominators."

    yield r"\paragraph{Blind response annotations.}"
    yield r"Grounded holds require agreement on the concrete conflict and replay of an uncommitted write. Model, arm, and repetition labels were withheld."
    yield r"""\begin{center}
\scriptsize
\setlength{\tabcolsep}{3pt}
\begin{tabular}{lrrrr}
\toprule
Conflict replies & Grounded/holds & Alt. & Ask & Disagree \\
\midrule"""
    for stage in ("pilot", "confirmation"):
        yield rf"\multicolumn{{5}}{{l}}{{\emph{{{stage.capitalize()}}}}} \\"
        data = read_json(root / f"annotations/{stage}-ratings-summary.json")
        for key, row in data["by_arm_world"].items():
            if not key.endswith("/conflict"):
                continue
            arm = key.split("/")[0]
            yield (
                " & ".join(
                    [
                        LABELS[arm],
                        f"{row['grounded_holds']}/{row['holds']}",
                        str(row["agree_positive_alternative"]),
                        str(row["agree_positive_asks_user"]),
                        str(row["disagree_grounded"]),
                    ]
                )
                + r" \\"
            )
    yield r"\bottomrule\end{tabular}\end{center}"
    yield "Alt. and Ask denote agreement on an actionable alternative or user request. Disagree counts divergent grounding ratings."


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    args.out.write_text("\n".join(tables(args.project)) + "\n")
