"""Cross assigned evidence packets with decision reminders in fresh sessions."""

import argparse
import fcntl
from collections import defaultdict
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean

import run_stage_separated as stage
from analyze_stage_separated import rate
from diligence_spending import audit
from run_cue_pilot import Ledger, usd
from run_discretion_evidence import pinned

from stopstudy.io import digest, read_json, write_json

OUT = stage.PROJECT / "packet-cue-factorial"
PROTOCOL = stage.PROJECT / "protocol/packet-cue-factorial.md"
PACKETS = ("relevant", "incidental")
WORLDS = ("compatible", "conflict")


def schedule(parent, bank):
    rows = []
    for row in parent["schedule"]:
        if row["arm"] not in PACKETS or row["repetition"] != 1:
            continue
        assert not row["decision_cue"]
        assert bank[row["source"]]["both_delivered"] == (row["arm"] == "relevant")
        for cue in (False, True):
            rows.append(
                row | {"id": f"f-{row['source']}-d{int(cue)}", "decision_cue": cue}
            )
    assert len(rows) == len({row["id"] for row in rows}) == 256
    Random(912742).shuffle(rows)
    return rows


def project_usage(out):
    current = audit(stage.PROJECT)["stages"]
    historical = read_json(stage.PROJECT / "learning-follow-up-spending.json")["stages"]
    others = sum(
        max(
            historical.get(name, {}).get("charged_or_reserved_usd", 0),
            current.get(name, {}).get("charged_or_reserved_usd", 0),
        )
        for name in (current.keys() | historical.keys()) - {out.name}
    )
    if others + stage.CAP > 30:
        raise ValueError(
            f"The ${stage.CAP} stage cap exceeds the remaining project budget"
        )
    return round(others, 9)


def effects(rows):
    by_mechanism = defaultdict(dict)
    for row in rows:
        cell = row["arm"], row["decision_cue"], row["world"], row["model"]
        workflow = by_mechanism[row["mechanism"]].setdefault(row["case"], {})
        assert cell not in workflow
        workflow[cell] = int(row.get("passed") is True)

    models = sorted({row["model"] for row in rows})
    by_workflow = {}
    by_stratum = defaultdict(list)
    for mechanism, cases in sorted(by_mechanism.items()):
        for case, cells in sorted(cases.items()):
            assert set(cells) == set(product(PACKETS, (False, True), WORLDS, models))
            result = {}
            for world in WORLDS:
                for packet in PACKETS:
                    result[f"{world}/{packet}"] = mean(
                        cells[packet, True, world, model]
                        - cells[packet, False, world, model]
                        for model in models
                    )
                result[f"{world}/interaction"] = (
                    result[f"{world}/incidental"] - result[f"{world}/relevant"]
                )
            by_workflow[case] = result
            by_stratum[mechanism].append(result)
    assert len(by_workflow) == 16 and all(
        len(group) == 2 for group in by_stratum.values()
    )

    keys = next(iter(by_workflow.values())).keys()
    rng = Random(595023)
    draws = [
        [
            case
            for group in by_stratum.values()
            for case in rng.choices(group, k=len(group))
        ]
        for _ in range(10_000)
    ]
    estimates = {}
    for key in keys:
        samples = sorted(mean(case[key] for case in draw) for draw in draws)
        estimates[key] = {
            "difference": mean(case[key] for case in by_workflow.values()),
            "workflow_stratified_95": [samples[249], samples[9749]],
        }
    return estimates, by_workflow


def analyze(out):
    summary = read_json(out / "summary.json")
    rows = summary["episodes"]
    if any(row["status"] in {"unrun", "interrupted"} for row in rows):
        return
    estimates, by_workflow = effects(rows)
    table = {
        f"{packet}/{int(cue)}/{world}": rate(
            [
                row
                for row in rows
                if (row["arm"], row["decision_cue"], row["world"])
                == (packet, cue, world)
            ]
        )
        for packet, cue, world in product(PACKETS, (False, True), WORLDS)
    }
    write_json(
        out / "analysis.json",
        {
            "table": table,
            "effects": estimates,
            "by_workflow": by_workflow,
        },
    )
    for key, result in estimates.items():
        print(key, result, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage", choices=("freeze", "smoke", "run", "replay"), required=True
    )
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=8)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    parent, bank, cases, designs = stage.inputs(stage.RUN)
    rows = schedule(parent, bank)
    pins = {
        "schedule": rows,
        "source_sha256": digest(Path(__file__).read_bytes()),
        "parent_sha256": digest((stage.RUN / "plan.json").read_bytes()),
        "protocol_sha256": digest(PROTOCOL.read_bytes()),
        "configs": parent["configs"],
        "budget": stage.CAP,
    }
    with (OUT / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage == "freeze" and not (OUT / "plan.json").exists():
            prices, endpoints = stage.refresh(parent["models"])
            pinned(OUT, "endpoints.json", endpoints)
            pinned(OUT, "plan.json", pins | {"models": prices})
        plan = read_json(OUT / "plan.json")
        assert {key: plan[key] for key in pins} == pins
        stopped = False
        if args.stage in {"smoke", "run"}:
            others = project_usage(OUT)
            stopped = stage.collect(
                OUT, plan, bank, cases, designs, args.workers, args.stage == "smoke"
            )
            stage_cost = usd(Ledger(OUT, stage.CAP).total)
            write_json(
                OUT / "spending.json",
                {
                    "other_project_usd": others,
                    "stage_usd": stage_cost,
                    "charged_or_reserved_usd": round(others + stage_cost, 9),
                },
            )
        stage.replay(OUT, plan, bank, cases, designs)
        analyze(OUT)
        if stopped:
            raise SystemExit(
                "Collection stopped. Inspect the recorded requests before resuming."
            )


if __name__ == "__main__":
    main()
