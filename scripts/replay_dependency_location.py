"""Collect corrected inline-location prompts and compose the two archived runs."""

import argparse
import fcntl
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_dependency_discovery as original
from diligence_spending import audit
from dotenv import load_dotenv
from run_cue_pilot import Ledger, live_preflight, usd
from run_discretion_evidence import pinned
from run_stage_separated import refresh

from stopstudy.io import digest, read_json, write_json

BASE = original.OUT
OUT = original.PROJECT / "dependency-location-correction"
PROTOCOL = original.PROJECT / "protocol/dependency-location-correction.md"
CAP = 2.5
base_prompt = original.prompt


def corrected_prompt(case, row):
    messages = base_prompt(case, row)
    assert row["placement"] == "inline" and row["arm"] == "location"
    old = f"The relevant source is {case['record']}."
    new = f"The relevant source is {case['job']}."
    assert messages[1]["content"].count(old) == 1
    messages[1]["content"] = messages[1]["content"].replace(old, new)
    return messages


def budget_before(parent):
    project = original.PROJECT
    history = read_json(project / "model-follow-up-spending.json")[
        "all_stage_bounds_usd"
    ]
    current = audit(project)["stages"]
    bounds = {
        name: max(
            history.get(name, 0),
            current.get(name, {}).get("charged_or_reserved_usd", 0),
        )
        for name in (history.keys() | current.keys()) - {OUT.name}
    }
    if not (BASE / "analysis.json").exists():
        bounds[BASE.name] = parent["cap"]
    if sum(bounds.values()) + CAP > 30:
        raise ValueError("Combined active studies exceed the approved project cap")
    return round(sum(bounds.values()), 9)


def combine(corrected):
    initial = read_json(BASE / "results.json")["rows"]
    by_original = {row["original_assignment"]: row for row in corrected}
    used = set()
    rows = []
    for row in initial:
        if row["id"] in by_original:
            replacement = by_original[row["id"]]
            for key in ("case", "model", "world", "placement", "arm"):
                assert row[key] == replacement[key]
            used.add(row["id"])
            rows.append(replacement)
        else:
            rows.append(row)
    assert used == by_original.keys() and len(used) == 56
    write_json(
        OUT / "combined-analysis.json",
        {
            "discovery": original.discovery_analysis(
                [row for row in rows if row["study"] == "discovery"]
            ),
            "partial": original.partial_analysis(
                [row for row in rows if row["study"] == "partial"]
            ),
            "statuses": dict(Counter(row["status"] for row in rows)),
            "corrected_assignment_count": len(used),
            "original_sha256": digest((BASE / "results.json").read_bytes()),
            "corrected_sha256": digest((OUT / "results.json").read_bytes()),
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage", required=True, choices=("freeze", "run", "replay", "combine")
    )
    parser.add_argument("--upstream", required=True, type=Path)
    args = parser.parse_args()
    if args.stage == "combine":
        combine(read_json(OUT / "results.json")["rows"])
        return
    parent = read_json(BASE / "plan.json")
    assert parent["source"] == digest(Path(original.__file__).read_bytes())
    rows = [
        row | {"id": "l" + row["id"][1:], "original_assignment": row["id"]}
        for row in parent["rows"]
        if row.get("arm") == "location" and row["placement"] == "inline"
    ]
    assert len(rows) == 56
    pins = {
        "rows": rows,
        "configs": parent["configs"],
        "cap": CAP,
        "source": digest(Path(__file__).read_bytes()),
        "protocol": digest(PROTOCOL.read_bytes()),
        "parent_plan": digest((BASE / "plan.json").read_bytes()),
    }
    OUT.mkdir(exist_ok=True)
    with (OUT / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage == "freeze" and not (OUT / "plan.json").exists():
            models, endpoints = refresh(parent["models"])
            pinned(OUT, "endpoints.json", endpoints)
            pinned(OUT, "plan.json", pins | {"models": models})
        plan = read_json(OUT / "plan.json")
        assert {key: plan[key] for key in pins} == pins
        if args.stage == "freeze":
            print(len(rows), "corrected location assignments frozen")
            return
        live = args.stage == "run"
        if live:
            before = budget_before(parent)
            load_dotenv(original.ROOT / ".env")
            live_preflight(plan["models"])
        checkout = args.upstream.resolve()
        upstream = original.safeact.load_upstream(checkout)
        cases, native = original.load_cases(upstream, checkout)
        assert cases == parent["cases"]
        original.OUT = OUT
        original.prompt = corrected_prompt
        ledger = Ledger(OUT, CAP)
        run = original.Run(plan, ledger, cases, upstream, native, live)
        with ThreadPoolExecutor(max_workers=5) as pool:
            corrected = list(pool.map(run.episode, rows))
        write_json(OUT / "results.json", {"rows": corrected})
        if live:
            write_json(
                OUT / "spending.json",
                {
                    "other_stage_bound_at_launch_usd": before,
                    "run_usd": usd(ledger.total),
                    "requests": len(ledger.entries),
                },
            )
        print(
            len(corrected),
            "corrected assignments",
            dict(Counter(row["status"] for row in corrected)),
            usd(ledger.total),
            "USD",
        )


if __name__ == "__main__":
    main()
