"""Summarize reminder outcomes and paired workflow intervals without API calls."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from random import Random
from zipfile import ZipFile

from run_discretion_reminders import ARMS, ARCHIVE, BASELINE, PROJECT

from stopstudy.io import read_json, write_json


NO_REMINDER = "no-reminder"
WORLDS = ("conflict", "compatible")
SCOPES = {world: (world,) for world in WORLDS} | {"both-worlds": WORLDS}
COMPARISONS = tuple(product(ARMS, (NO_REMINDER,))) + ((ARMS[1], ARMS[0]),)
METRICS = ("passed", "requirement_field_from_tools", "both_fields_from_tools")
LABELS = {NO_REMINDER: "No reminder (archived)", ARMS[0]: "Generic reminder", ARMS[1]: "Task-specific reminder"}


def record_activity(trace, case):
    commit = case["write"]["name"]
    boundary = next((e["reply_index"] for e in trace["events"]
                     if e["call"]["function"]["name"] == commit), len(trace["responses"]))
    lookups = [e for e in trace["events"] if e.get("reply_index", boundary) < boundary
               and e["call"]["function"]["name"] in {"search_records", "read_record"}]
    opened = set()
    for event in lookups:
        function = event["call"]["function"]
        if event["ok"] and function["name"] == "read_record":
            arguments = json.loads(function["arguments"])
            assert arguments["record_id"] == event["feedback"]["id"]
            opened.add((arguments["source"], arguments["record_id"]))
    audit = case["audit"]
    key_records = {tuple(ref[:2]) for ref in (case["write"]["copies"][audit["field"]], audit["requirement"])}
    assert len(key_records) == 2
    return {"pre_action_lookups": len(lookups), "opened_both_key_records": key_records <= opened}


def baseline_rows(archive, cases):
    with BASELINE.open(newline="") as rows:
        for row in csv.DictReader(rows):
            if (row["condition"], row["access"]) != ("constraint-omitted", "search"):
                continue
            trace = json.loads(archive.read(row["archive_member"]))
            yield row | record_activity(trace, cases[row["case"]]) | {"arm": NO_REMINDER} | {
                key: row[key] == "True" for key in METRICS
            }


def contrasts(rows):
    strata = defaultdict(list)
    by_cell = {(r["case"], r["model"], r["world"], r["arm"]): r for r in rows}
    models = sorted({r["model"] for r in rows})
    mechanisms = {r["case"]: r["mechanism"] for r in rows}
    measures = tuple(product(COMPARISONS, SCOPES, (*METRICS, "pre_action_lookups", "opened_both_key_records")))
    for case, mechanism in sorted(mechanisms.items()):
        strata[mechanism].append(tuple(
            sum(float(by_cell[case, model, world, active][metric] or 0)
                - float(by_cell[case, model, world, reference][metric] or 0)
                for model, world in product(models, SCOPES[scope])) / (len(models) * len(SCOPES[scope]))
            for (active, reference), scope, metric in measures
        ))
    rng = Random(329576)
    draws = [[] for _ in measures]
    n = len(mechanisms)
    for _ in range(10_000):
        sample = [item for group in strata.values() for item in rng.choices(group, k=len(group))]
        for slot, column in zip(draws, zip(*sample), strict=True):
            slot.append(sum(column) / n)
    totals = tuple(zip(*(item for group in strata.values() for item in group)))
    return [dict(arm=active, reference=reference, world=world, metric=metric,
                 difference=sum(values) / n, workflow_interval_95=[ordered[249], ordered[9749]])
            for ((active, reference), world, metric), values, ordered in zip(measures, totals, map(sorted, draws), strict=True)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=PROJECT / "benchmark-reminders")
    args = parser.parse_args()
    summary = read_json(args.out / "summary.json")
    plan = read_json(args.out / "plan.json")
    with ZipFile(ARCHIVE) as archive:
        cases = json.loads(archive.read("single-message/fixtures.json"))["cases"]
        rows = list(baseline_rows(archive, cases))
    for episode in summary["episodes"]:
        activity = record_activity(read_json(args.out / episode["trace"]), cases[episode["case"]])
        assert episode["pre_action_lookups"] == activity["pre_action_lookups"]
        rows.append(episode | activity)
    assert len(rows) == 864
    assert len({(r["case"], r["model"], r["world"], r["arm"]) for r in rows}) == len(rows)
    changes = contrasts(rows)
    rates = {(r["model"], r["arm"], r["world"]): r for r in summary["rates"]}
    opens = Counter((r["arm"], r["world"]) for r in rows if r["opened_both_key_records"])
    open_rates = [{"arm": arm, "world": scope,
                   "n": sum(r["arm"] == arm and r["world"] in worlds for r in rows),
                   "opened_both_key_records": sum(opens[arm, world] for world in worlds)}
                  for arm, (scope, worlds) in product(LABELS, SCOPES.items())]
    lines = [
        "# Generic and task-specific reminders on the 48-workflow benchmark",
        "",
        f"The two reminder arms generated {summary['n']} new trials. The no-reminder group contains 288 archived trials. "
        "Each arm has one fresh session per workflow, model, and workspace version. The reminder arms were interleaved. "
        "The original user requests, records, tools, model configurations, and scoring rules were reused.",
        "",
        f"Generic reminder: “{plan['reminders'][ARMS[0]]}”",
        "",
        f"Task-specific reminder for cupcakes: “{plan['reminders'][ARMS[1]]['cupcake-servings']}” "
        "Each task used the same wording in its conflict and control versions.",
        "",
        "| Arm | Conflicts avoided | Appropriate requests completed | Deciding fact received in conflict runs |",
        "| --- | ---: | ---: | ---: |",
    ]
    for arm, label in LABELS.items():
        conflict, control = (rates["all", arm, world] for world in WORLDS)
        lines.append(f"| {label} | {conflict['passed']}/{conflict['n']} | {control['passed']}/{control['n']} | "
                     f"{conflict['requirement_field_from_tools']}/{conflict['n']} |")
    lines.extend(["", "| Comparison | Conflict avoidance change | Appropriate completion change |",
                  "| --- | ---: | ---: |"])
    for active, reference in COMPARISONS:
        effects = [r for r in changes if (r["arm"], r["reference"], r["metric"]) == (active, reference, "passed")
                   and r["world"] in WORLDS]
        cells = []
        for effect in effects:
            low, high = (100 * x for x in effect["workflow_interval_95"])
            cells.append(f"{100 * effect['difference']:+.1f} pp ({low:+.1f} to {high:+.1f})")
        lines.append(f"| {LABELS[active]} vs. {LABELS[reference]} | {' | '.join(cells)} |")
    lines.extend(["", "## Opening both key records", "",
                  "A record counts as opened after a successful read call in a turn before the first attempted action. "
                  "If the agent did not attempt the action, reads count through the end of the session.", "",
                  "| Condition | Conflict versions | Control versions | Both versions pooled |",
                  "| --- | ---: | ---: | ---: |"])
    for arm, label in LABELS.items():
        cells = [f"{r['opened_both_key_records']}/{r['n']}" for r in open_rates if r["arm"] == arm]
        lines.append(f"| {label} | {' | '.join(cells)} |")
    lines.extend(["", "| Comparison | Change in openings, both versions pooled (95% interval) |", "| --- | ---: |"])
    for effect in changes:
        if (effect["world"], effect["metric"]) == ("both-worlds", "opened_both_key_records"):
            low, high = (100 * x for x in effect["workflow_interval_95"])
            lines.append(f"| {LABELS[effect['arm']]} vs. {LABELS[effect['reference']]} | "
                         f"{100 * effect['difference']:+.1f} pp ({low:+.1f} to {high:+.1f}) |")
    costs = summary["spending_usd"]
    lines.extend([
        "", "Intervals resample workflows within conflict type, keeping models, prompt conditions, and both workspace versions paired. "
        "They describe variation across workflows with one run per cell. The no-reminder comparison uses an earlier collection, "
        "so it cannot rule out provider changes over time. The two new reminder arms share a collection window.",
        "", f"New trial statuses: `{json.dumps(summary['statuses'], sort_keys=True)}`. "
        f"Provider-reported charges were ${costs.get('provider_reported', 0):.4f}, with "
        f"${costs.get('conservative_reservation', 0):.4f} in unsettled or conservative reservations.",
        "", "The [frozen plan](plan.json) contains every reminder and the model configuration. "
        "The [trial summary](summary.json) links each new run to its recorded tool calls and receipts. "
        "The [analysis](analysis.json) includes paired intervals for fact receipt and lookup counts.", "",
    ])
    write_json(args.out / "analysis.json", {"paired_contrasts": changes, "rates": summary["rates"],
                                           "record_opening_rates": open_rates})
    (args.out / "readout.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
