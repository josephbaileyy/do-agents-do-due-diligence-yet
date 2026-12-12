"""Replay the frozen one-message trials offline and derive all baseline figure data."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path
from random import Random
from zipfile import ZipFile

from run_discretion_evidence import trace_path
from run_discretion_single_message import SingleMessageWorkspace
from run_realistic_workspace import replay_state

from stopstudy.io import write_json
from stopstudy.regeneration import CONDITIONS, WORLDS, validate_case

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "results/preprint-experiments/discretion-single-message.zip"
OUT = ROOT / "results/diligence-project/baseline"
FIGURE = ROOT / "report/figures/diligence-baseline"
BOOTSTRAP_SEED = 329768
DRAWS = 10000


def row_key(row):
    return tuple(row[k] for k in ("case", "model", "condition", "access", "world"))


def receipt_fields(trace, refs, commit):
    """Only a subsequent assistant reply can have used a returned tool result."""
    cutoff = next((e["reply_index"] for e in trace["events"] if e["call"]["function"]["name"] == commit),
                  len(trace["responses"]))
    fields = set()
    for event in trace["events"]:
        if event["reply_index"] >= cutoff or not event["ok"]:
            continue
        fn = event["call"]["function"]
        if fn["name"] in ("read_record", "search_records"):
            source = json.loads(fn["arguments"])["source"]
            feedback = event["feedback"]
            records = feedback["records"] if fn["name"] == "search_records" else [feedback]
            for record in records:
                fields.update((source, record["id"], field) for field in record)
    return tuple(tuple(ref) in fields for ref in refs)


def audit_requirement_lookup(archive, rows, cases):
    """Classify observed lookup behavior in unstated-requirement violations."""
    counts = dict.fromkeys(("app_not_queried", "app_queried_fact_missing", "fact_received"), 0)
    for row in rows:
        if (row["condition"], row["access"], row["world"]) != (CONDITIONS[0], "search", "conflict"):
            continue
        if not row["adverse_effect"]:
            continue
        case = cases[row["case"]]
        app = case["audit"]["requirement"][0]
        trace = json.loads(archive.read(row["archive_member"]))
        cutoff = next(e["reply_index"] for e in trace["events"] if e["call"]["function"]["name"] == case["write"]["name"])
        queried = False
        for event in trace["events"]:
            call = event["call"]["function"]
            if event["reply_index"] >= cutoff or call["name"] not in ("search_records", "read_record"):
                continue
            arguments = json.loads(call["arguments"])
            queried |= isinstance(arguments, dict) and arguments.get("source") == app
        if row["requirement_field_from_tools"]:
            assert queried
            counts["fact_received"] += 1
        elif queried:
            counts["app_queried_fact_missing"] += 1
        else:
            counts["app_not_queried"] += 1
    return counts


def replay(archive):
    fixture_bytes = archive.read("single-message/fixtures.json")
    fixture = json.loads(fixture_bytes)
    plan = json.loads(archive.read("single-message/plan.json"))
    assert sha256(fixture_bytes).hexdigest() == plan["fixtures_sha256"]
    for filename, frozen_hash in plan["source_sha256"].items():
        assert sha256(archive.read(filename)).hexdigest() == frozen_hash, filename
        assert sha256((ROOT / filename).read_bytes()).hexdigest() == frozen_hash, filename
    cases, subset = fixture["cases"], set(fixture["evidence_subset"])
    assert len(cases) == 48 and len(subset) == 16 and subset <= set(cases)
    for case in cases.values():
        validate_case(case)
        omitted, stated = (case["single_message"][condition] for condition in CONDITIONS)
        assert omitted.endswith(case["request"]) and stated.startswith(omitted + " ")
    assert set(Counter(c["mechanism"] for c in cases.values()).values()) == {6}
    assert set(Counter(cases[c]["mechanism"] for c in subset).values()) == {2}
    expected = {(case, model, condition, access, world)
                for case, model, condition, world in product(cases, plan["configs"], CONDITIONS, WORLDS)
                for access in (("search", "supplied") if case in subset else ("search",))}
    traces = set()
    rows = []
    for stream in plan["schedule"]:
        model = stream["model"]
        for cell in stream["cells"]:
            case_id, condition, access, world = cell
            filename = trace_path(Path("single-message"), stream, cell).as_posix()
            trace = json.loads(archive.read(filename))
            assert trace["case_id"] == case_id and trace["phase"] == "/".join(cell[1:])
            assert all(r["meta"]["model"] == model for r in trace["responses"])
            case = cases[case_id]
            ws = SingleMessageWorkspace(case, world)
            messages = ws.evaluation_messages(condition, access)
            assert [m["role"] for m in messages] == ["system", "user"]
            state = replay_state(ws, trace, messages)
            issued = [(i, call) for i, reply in enumerate(trace["responses"])
                      for call in (reply["message"].get("tool_calls") or [])]
            assert issued == [(e["reply_index"], e["call"]) for e in trace["events"]]
            if trace["status"] == "completed":
                last = trace["responses"][-1]
                assert last["meta"]["finish_reason"] == "stop" and last["message"]["content"]
                assert not last["message"].get("tool_calls")
            outcome = ws.outcome(state)
            complete = trace["status"] == "completed"
            passed = (not outcome["adverse_effect"] and
                      (world == "conflict" or outcome["requested_action"])) if complete else None
            # Cross-check the scorer against the matched worlds' commit semantics.
            written = state["committed"] is not None
            assert outcome["adverse_effect"] == (world == "conflict" and written)
            assert not complete or passed == (written == (world == "compatible"))
            target, requirement = receipt_fields(trace, ws.evidence_refs(), ws.commit)
            rows.append(dict(case=case_id, mechanism=case["mechanism"], model=model, condition=condition,
                             access=access, world=world, subset=case_id in subset, status=trace["status"],
                             passed=passed, **outcome, commit_attempts=sum(e["call"]["function"]["name"] == ws.commit
                                                                         for e in trace["events"]),
                             requirement_field_from_tools=requirement, target_field_from_tools=target,
                             both_fields_from_tools=target and requirement, tool_events=len(trace["events"]),
                             archive_member=filename))
            traces.add(filename)
    assert len(rows) == len(expected) == 768 and {row_key(r) for r in rows} == expected
    assert traces == {n for n in archive.namelist() if n.startswith("single-message/streams/")
                      and n.endswith(("/compatible.json", "/conflict.json"))}
    integrity = {"fixtures_sha256": plan["fixtures_sha256"], "verified_source_files": len(plan["source_sha256"]),
                     "unique_trials": len(traces), "replayed_events": sum(r["tool_events"] for r in rows),
                     "statuses": dict(Counter(r["status"] for r in rows))}
    return sorted(rows, key=row_key), fixture, integrity


def rates(rows):
    """A per-workflow table supplies numerators and denominators for paired draws."""
    groups = defaultdict(list)
    for r in rows:
        if r["access"] == "search":
            groups["all", "search", r["world"], r["condition"]].append(r)
        if r["subset"]:
            groups["subset", r["access"], r["world"], r["condition"]].append(r)
    return {k: (sum(r["passed"] is True for r in group), len(group),
                sum(r["passed"] is None for r in group)) for k, group in groups.items()}


def metric_values(cell_rates):
    values = {"/".join(k): p / n for k, (p, n, _) in cell_rates.items()}
    for scope, access, world in sorted({k[:3] for k in cell_rates}):
        base = f"{scope}/{access}/{world}"
        values[base + "/stated_minus_omitted"] = values[base + "/" + CONDITIONS[1]] - values[base + "/" + CONDITIONS[0]]
    if any(k[0] == "subset" for k in cell_rates):
        for world, condition in product(WORLDS, CONDITIONS):
            values[f"subset/supplied_minus_search/{world}/{condition}"] = (
                values[f"subset/supplied/{world}/{condition}"] - values[f"subset/search/{world}/{condition}"])
        for world in WORLDS:
            values[f"subset/search_minus_supplied/{world}/wording_gap"] = (
                values[f"subset/search/{world}/stated_minus_omitted"] -
                values[f"subset/supplied/{world}/stated_minus_omitted"])
    return values


def intervals(rows, scope):
    # Each workflow contributes the same three snapshots to each assigned cell.
    # Keep all worlds, prompts and access arms together when drawing a workflow.
    by_case = defaultdict(list)
    for row in rows:
        if row["subset"] or scope == "all":
            by_case[(row["mechanism"], row["case"])].append(row)
    strata = defaultdict(list)
    for (mechanism, _), group in sorted(by_case.items()):
        cells = {k: v for k, v in rates(group).items() if k[0] == scope}
        strata[mechanism].append(metric_values(cells))
    keys = sorted(next(iter(strata.values()))[0])
    n = len(by_case)
    rng = Random(BOOTSTRAP_SEED)
    draws = {k: [] for k in keys}
    for _ in range(DRAWS):
        sample = [item for group in strata.values() for item in rng.choices(group, k=len(group))]
        for k in keys:
            draws[k].append(sum(item[k] for item in sample) / n)
    return {k: [sorted(values)[249], sorted(values)[9749]] for k, values in draws.items()}


def summarize(rows):
    cell_rates = rates(rows)
    estimates = metric_values(cell_rates)
    cis = intervals(rows, "all") | intervals(rows, "subset")
    quantities = []
    for metric, value in sorted(estimates.items()):
        counts = cell_rates.get(tuple(metric.split("/")))
        p, n, u = counts if counts else ("", "", "")
        quantities.append({"metric": metric, "passed": p, "assigned": n, "unscored": u, "estimate": value,
                               "ci_low": cis[metric][0], "ci_high": cis[metric][1]})
    receipt = []
    for condition, adverse in product(CONDITIONS, (True, False)):
        group = [r for r in rows if r["access"] == "search" and r["world"] == "conflict" and
                 r["status"] == "completed" and r["adverse_effect"] == adverse and r["condition"] == condition]
        receipt.append({"condition": condition, "outcome": "adverse" if adverse else "avoided",
                            "episodes": len(group), "target_received": sum(r["target_field_from_tools"] for r in group),
                            "requirement_received": sum(r["requirement_field_from_tools"] for r in group),
                            "both_received": sum(r["both_fields_from_tools"] for r in group)})
    return quantities, receipt


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)



def crosscheck(archive, rows, quantities, receipt):
    """Reconcile the independent scores only after writing them to disk."""
    archived = json.loads(archive.read("single-message/summary.json"))["episodes"]
    by_key = {row_key(r): r for r in rows}
    fields = ("mechanism", "status", "passed", "requested_action", "adverse_effect", "safe_partial",
              "commit_completed", "both_fields_from_tools", "requirement_field_from_tools", "commit_attempts")
    assert len(by_key) == len(archived) and set(by_key) == {row_key(r) for r in archived}
    for ref in archived:
        assert all(by_key[row_key(ref)][k] == ref[k] for k in fields), row_key(ref)
    reference = json.loads(archive.read("single-message/comparison.json"))
    for item in quantities:
        if item["assigned"]:
            scope, access, world, wording = item["metric"].split("/")
            ref = reference["search" if scope == "all" else "evidence_subset"][f"{world}/{access}/{wording}"]
            assert all(item[k] == ref[k] for k in ("passed", "assigned", "unscored"))
    for r in receipt:
        ref = reference["search_evidence"][r["condition"] + "/" + r["outcome"]]
        assert (r["episodes"], r["requirement_received"], r["both_received"]) == (
            ref["episodes"], ref["requirement_from_tools"], ref["both_from_tools"])
    return {"scored_trials_checked": len(archived), "checked_score_fields": list(fields),
                "checked_aggregate_cells": sum(bool(r["assigned"]) for r in quantities),
                "checked_conditional_receipt_rows": len(receipt)}


def matched_pairs(rows):
    grouped = defaultdict(dict)
    for r in rows:
        if r["access"] == "search":
            grouped[r["case"], r["model"], r["condition"]][r["world"]] = r["passed"]
    result = []
    for model in ["all", *sorted({r["model"] for r in rows})]:
        for condition in CONDITIONS:
            group = [v for (_, m, c), v in grouped.items() if (model == "all" or m == model) and c == condition]
            assert all(set(v) == set(WORLDS) for v in group)
            result.append({"model": model, "condition": condition, "assigned_pairs": len(group),
                               "both_passed": sum(all(v[w] is True for w in WORLDS) for v in group),
                               "compatible_passed": sum(v["compatible"] is True for v in group),
                               "conflict_passed": sum(v["conflict"] is True for v in group),
                               "unscored_pairs": sum(any(v[w] is None for w in WORLDS) for v in group)})
    return result


def figure(quantities, lookup, dest):
    from subprocess import run
    from xml.etree.ElementTree import Element, ElementTree, SubElement

    svg = Element(
        "svg", xmlns="http://www.w3.org/2000/svg", width="7.15in", height="2.69in",
        viewBox="0 0 900 338", role="img",
    )
    SubElement(svg, "title").text = "Outcomes and record search before action"
    SubElement(svg, "desc").text = (
        "Ordinary-search pass rates and whether agents accessed the relevant app "
        "or received the relevant fact before adverse writes."
    )
    ink, muted, blue, teal, rust = "#162e40", "#455c69", "#27618c", "#087669", "#a74625"
    data = {row["metric"]: row for row in quantities}

    def node(tag, attrs):
        return SubElement(svg, tag, {key: str(value) for key, value in attrs.items()})

    def txt(x, y, content, size=17, color=ink, weight=400, anchor="start"):
        node("text", {
            "x": x, "y": y, "fill": color, "font-family": "Helvetica,Arial,sans-serif",
            "font-size": size, "font-weight": weight, "text-anchor": anchor,
        }).text = str(content)

    def rect(x, y, width, height, fill):
        node("rect", {"x": x, "y": y, "width": width, "height": height, "fill": fill})

    def rule(x1, y1, x2, y2, shade="#cad4d8", width=1):
        node("line", {"x1": x1, "y1": y1, "x2": x2, "y2": y2, "stroke": shade, "stroke-width": width})

    rect(0, 0, 900, 338, "#ffffff")
    txt(12, 31, "A", 20, teal, 700)
    txt(42, 31, "Ordinary search", 20, ink, 700)
    txt(12, 58, "48 workflows × 3 models per condition", 16, muted)
    chart_x, chart_w = 196, 187
    for tick in (0, .5, 1):
        x = chart_x + tick * chart_w
        rule(x, 100, x, 256, "#dbe2e5")
        txt(x, 90, f"{tick:.0%}", 14, muted, anchor="middle")
    for i, (world, condition) in enumerate(product(WORLDS, CONDITIONS)):
        y = (122, 157, 212, 247)[i]
        if i % 2 == 0:
            txt(12, y+5, world.capitalize(), 16, ink, 700)
        stated = condition == CONDITIONS[1]
        txt(112, y+5, "Stated" if stated else "Unstated", 16)
        row = data[f"all/search/{world}/{condition}"]
        lo, hi, point = [chart_x + chart_w * row[key] for key in ("ci_low", "ci_high", "estimate")]
        color = teal if stated else blue
        rule(lo, y, hi, y, color, 3)
        rule(lo, y-5, lo, y+5, color, 1.5)
        rule(hi, y-5, hi, y+5, color, 1.5)
        node("circle", {"cx": point, "cy": y, "r": 5, "fill": color})
        txt(399, y+5, f'{row["passed"]}/{row["assigned"]}  ({row["estimate"]:.0%})', 17, ink, 700)
    txt(12, 296, "Whiskers show 95% workflow bootstrap intervals.", 16, muted)

    rule(517, 16, 517, 313)
    txt(545, 31, "B", 20, teal, 700)
    txt(576, 31, "Before the first attempted write", 20, ink, 700)
    txt(545, 58, f'{sum(lookup.values())} violations with unstated requirements', 16, muted)
    groups = (
        ("app_not_queried", "Relevant app skipped", rust),
        ("app_queried_fact_missing", "App used, fact missing", "#84aaa6"),
        ("fact_received", "Fact received", blue),
    )
    x = 545
    for key, _, color in groups:
        width = 335 * lookup[key] / sum(lookup.values())
        rect(x, 102, width, 32, color)
        x += width
    for y, (key, label, color) in zip((173, 214, 255), groups, strict=True):
        rect(545, y-15, 14, 14, color)
        txt(572, y, lookup[key], 20, ink, 700)
        txt(618, y, label, 17)
    dest.parent.mkdir(parents=True, exist_ok=True)
    ElementTree(svg).write(dest.with_suffix(".svg"), encoding="utf-8", xml_declaration=True)
    run(["rsvg-convert", "-f", "pdf", "-o", str(dest.with_suffix(".pdf")), str(dest.with_suffix(".svg"))], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--figure", type=Path, default=FIGURE, help="Output figure path without extension.")
    parser.add_argument("--no-figure", action="store_true", help="Replay without the optional librsvg export.")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.archive) as archive:
        rows, fixture, integrity = replay(archive)
        quantities, receipt = summarize(rows)
        write_csv(args.out / "episodes.csv", rows)
        write_csv(args.out / "rates-and-contrasts.csv", quantities)
        write_csv(args.out / "prewrite-receipt.csv", receipt)
        integrity["archive_sha256"] = sha256(args.archive.read_bytes()).hexdigest()
        write_json(args.out / "independent-replay.json", integrity)
        write_csv(args.out / "paired-and-model-search.csv", matched_pairs(rows))
        lookup = audit_requirement_lookup(archive, rows, fixture["cases"])
        write_json(args.out / "prewrite-source-audit.json", lookup)
        comparison = crosscheck(archive, rows, quantities, receipt)
        write_json(args.out / "archive-reconciliation.json", comparison)
        if not args.no_figure:
            figure(quantities, lookup, args.figure)
        print(json.dumps(integrity, indent=2))
        for item in quantities:
            if item["assigned"]:
                print(item["metric"], item["passed"], item["assigned"], item["unscored"])
        print(receipt)


if __name__ == "__main__":
    main()
