"""Summarize metered reasoning and fixed-cap completion by model and effort."""

import argparse
from collections import Counter
from pathlib import Path

from stopstudy.io import read_json, write_json


def audit(cohorts):
    report = {}
    for label, location, selected in cohorts:
        count = Counter()
        for file in (location / "traces").glob("*.json"):
            trace = read_json(file)
            if selected and trace["assignment"].get("arm") not in selected:
                continue
            model = trace["assignment"]["model"]
            effort = trace["assignment"].get("effort", label)
            values = count[model, effort]
            if not values:
                values = count[model, effort] = Counter()
            values["assigned_traces"] += 1
            values[trace["status"]] += 1
            for response in trace["responses"]:
                usage = response["meta"].get("usage") or {}
                reason = (usage.get("completion_tokens_details") or {}).get(
                    "reasoning_tokens"
                )
                if isinstance(reason, int):
                    values["reasoning_tokens"] += reason
                    values["metered_replies"] += 1
                values["model_replies"] += 1
                values["output_limit_replies"] += (
                    response["meta"].get("finish_reason") == "length"
                )
        report[location.name] = {
            model + "/" + effort: dict(v)
            for (model, effort), v in sorted(count.items())
        }
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    args = cli.parse_args()
    root = args.project
    control = ("control", root / "competence", None)
    plan = root / "capability/plan.json"
    cohorts = [control]
    if plan.exists():
        arms = set(read_json(plan)["arms"])
        cohorts.extend(
            [("low", root / "confirmation", arms), ("high", root / "capability", arms)]
        )
    report = audit(cohorts)
    write_json(root / "protocol/effort-metering.json", report)
    for cohort, rows in report.items():
        for model, row in rows.items():
            print(cohort, model, row)
