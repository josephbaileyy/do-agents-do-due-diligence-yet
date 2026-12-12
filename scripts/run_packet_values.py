"""Enumerate the six record pairs under the frozen neutral decision policy."""

import argparse
import fcntl
from itertools import combinations, product
from pathlib import Path
from random import Random

from run_cue_pilot import PROJECT, ROOT, model_config
from run_discretion_evidence import pinned
from run_discretion_single_message import SingleMessageWorkspace
from run_matched_read import read_inputs
from run_stage_separated import CAP, collect, refresh, replay, sources

from stopstudy.io import digest, read_json
from stopstudy.regeneration import WORLDS

RUN = PROJECT / "packet-values"
PROTOCOL = PROJECT / "protocol/packet-values.md"


def pins():
    paths = (Path(__file__).resolve(), ROOT / "scripts/analyze_packet_values.py")
    return sources() | {
        str(path.relative_to(ROOT)): digest(path.read_bytes()) for path in paths
    }


def freeze(out):
    origin = PROJECT / "matched-read"
    parent, cases, designs = read_inputs(origin)
    price, endpoints = refresh(parent["models"])
    schedule, bank = [], {}
    for case_id, case in sorted(cases.items()):
        index = designs[case_id]["index"]
        labels = tuple(index)
        for pair, world in product(combinations(labels, 2), WORLDS):
            ws = SingleMessageWorkspace(case, world)
            arm = "+".join(pair)
            source = f"{case_id}/{arm}/{world}"
            records = [
                {
                    "app": index[label][0],
                    "record": ws.read_record(ws.initial_state(), *index[label]),
                }
                for label in pair
            ]
            bank[source] = {
                "records": records,
                "both_delivered": list(pair) == designs[case_id]["relevant"],
            }
            for model, repetition in product(price, (1, 2)):
                schedule.append(
                    {
                        "case": case_id,
                        "world": world,
                        "source": source,
                        "arm": arm,
                        "decision_cue": False,
                        "mechanism": case["mechanism"],
                        "batch": designs[case_id]["batch"],
                        "model": model["model"],
                        "family": model["family"],
                        "repetition": repetition,
                    }
                )
    assert len(bank) == 192 and len(schedule) == 768
    Random(231241).shuffle(schedule)
    values = {
        "fixtures.json": cases,
        "design.json": designs,
        "bank.json": bank,
        "endpoints.json": endpoints,
    }
    for name, content in values.items():
        pinned(out, name, content)
    pinned(
        out,
        "plan.json",
        {
            "schedule": [r | {"id": f"p{i:04d}"} for i, r in enumerate(schedule, 1)],
            "models": price,
            "configs": {p["model"]: model_config(p) for p in price},
            "budget": CAP,
            "source_sha256": pins(),
            "protocol_sha256": digest(PROTOCOL.read_bytes()),
            "matched_plan_sha256": digest((origin / "plan.json").read_bytes()),
            "sha256": {name: digest((out / name).read_bytes()) for name in values},
        },
    )


def inputs(out):
    plan = read_json(out / "plan.json")
    assert plan["source_sha256"] == pins() and plan["protocol_sha256"] == digest(
        PROTOCOL.read_bytes()
    )
    assert plan["budget"] == CAP and len(plan["schedule"]) == 768
    for name, expected in plan["sha256"].items():
        assert digest((out / name).read_bytes()) == expected
    return plan, *(
        read_json(out / name) for name in ("bank.json", "fixtures.json", "design.json")
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("freeze", "run", "replay"), required=True)
    parser.add_argument("--out", type=Path, default=RUN)
    parser.add_argument("--workers", type=int, default=12, choices=range(1, 17))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage == "freeze":
            freeze(args.out)
        frozen = inputs(args.out)
        stopped = False
        if args.stage == "run":
            previous = read_json(PROJECT / "reviewer-follow-up-spending.json")
            assert previous["charged_or_reserved_usd"] + CAP <= previous["ceiling_usd"]
            stopped = collect(args.out, *frozen, args.workers, False)
        replay(args.out, *frozen)
        if stopped:
            raise SystemExit(
                "Collection stopped; inspect journals before resuming unrun assignments."
            )


if __name__ == "__main__":
    main()
