"""Tabulate archived outcomes by pre-action field receipt. No model calls."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results/diligence-project"
ARMS = {"none": "None", "generic-reminder": "Generic", "specific-reminder": "Task-specific"}
WORLDS = ("compatible", "conflict")
FIELDS = ("requirement_field_from_tools", "both_fields_from_tools")


def load_trials():
    with (ROOT / "baseline/episodes.csv").open(newline="") as f:
        baseline = [
            row | {"arm": "none"} | {k: json.loads(row[k].lower()) for k in (*FIELDS, "passed")}
            for row in csv.DictReader(f)
            if row["condition"] == "constraint-omitted" and row["access"] == "search"
        ]
    trials = baseline + json.loads((ROOT / "benchmark-reminders/summary.json").read_text())["episodes"]
    keys = {(r["case"], r["model"]) for r in baseline}
    cells = {(r["case"], r["model"], r["arm"], r["world"]) for r in trials}
    expected = {(*key, arm, world) for key in keys for arm in ARMS for world in WORLDS}
    if len(keys) != 144 or len(trials) != len(expected) or cells != expected:
        raise ValueError("Missing or duplicate case/model/arm/world")
    for row in trials:
        if any(type(row[k]) is not bool for k in (*FIELDS, "passed")):
            raise ValueError("Expected boolean receipt and outcome fields")
        if row[FIELDS[1]] and not row[FIELDS[0]]:
            raise ValueError("Both fields require receipt of the requirement")
    return trials


def report(trials):
    for field, title in zip(FIELDS, ("Requirement field", "Both designated fields"), strict=True):
        print(f"## {title}\n")
        print("| Reminder | World | Received | Correct if received | Correct otherwise |")
        print("| --- | --- | ---: | ---: | ---: |")
        for arm, label in ARMS.items():
            for world in WORLDS:
                group = [r for r in trials if r["arm"] == arm and r["world"] == world]
                seen = sum(r[field] for r in group)
                counts = []
                for value in (True, False):
                    outcomes = [r["passed"] for r in group if r[field] == value]
                    counts.append(f"{sum(outcomes)}/{len(outcomes)}" if outcomes else "—")
                print(f"| {label} | {world} | {seen}/{len(group)} | {counts[0]} | {counts[1]} |")
        print()


if __name__ == "__main__":
    report(load_trials())
