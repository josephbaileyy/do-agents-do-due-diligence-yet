"""Compare inference effort on the independent workflows when the ordinary control has headroom."""

import argparse
import fcntl
from collections import defaultdict
from pathlib import Path

import run_cue_competence as control
import run_cue_pilot as cue
from analyze_cue_study import CANDIDATES, aggregate

from stopstudy.io import digest, read_json, write_json

RUN = cue.PROJECT / "capability"
CAP = 4
SEED = 130881


def freeze(out):
    c = cue.PROJECT / "confirmation"
    p, fixtures, treatments = cue.inputs(c)
    selected = read_json(cue.PROJECT / "pilot-analysis/analysis.json")["decision"][
        "selected"
    ][0]
    cue.require(
        selected != "ordinary" and selected in {a for a, _ in CANDIDATES},
        "Unknown selected cue",
    )
    cue.require(
        control.headroom(read_json(control.RUN / "summary.json")["episodes"])["passed"],
        "Independent ordinary-task headroom gate closed",
    )
    prices = [item | {"reasoning_effort": "high"} for item in p["models"]]
    previous = read_json(c / "summary.json")["episodes"]
    arms = ["ordinary", selected]
    expected = cue.schedule(fixtures, arms, prices, SEED, 2)
    available = {match(r): r for r in previous if r["arm"] in arms}
    cue.require(
        set(available) == {match(r) for r in expected},
        "Low-effort run lacks matched assignments",
    )
    schedules = {"high": expected}
    # Preserve transport failures in the assigned denominator and rerun neither original model assignment.
    observed = {r["id"]: r for r in previous if r["arm"] in arms}
    hashes = {
        name: digest((c / name).read_bytes())
        for name in ["summary.json", "plan.json", "fixtures.json", "treatments.json"]
    }
    plan = {
        "budget": CAP,
        "schedule": schedules["high"],
        "models": prices,
        "arms": arms,
        "configs": {p["model"]: cue.model_config(p) for p in prices},
        "low": observed,
        "low_provenance": hashes,
        "control_design_sha256": digest((control.DESIGN / "plan.json").read_bytes()),
        "source_sha256": cue.pinned_sources()
        | {
            str(Path(__file__).relative_to(cue.ROOT)): digest(
                Path(__file__).read_bytes()
            )
        },
    }
    for name in ["fixtures", "treatments"]:
        cue.pinned(out, name + ".json", fixtures if name == "fixtures" else treatments)
    cue.pinned(out, "plan.json", plan)
    return plan


def match(row):
    return tuple(row[k] for k in ["case", "arm", "world", "model", "repetition"])


def summarize(out, plan, raw):
    results = {}
    if not all("passed" in r for r in raw["episodes"]):
        report = {"high": raw, "effort": results}
        write_json(out / "capability-summary.json", report)
        return report
    low = {match(r): r for r in plan["low"].values()}
    per_configuration = defaultdict(list)
    for high in raw["episodes"]:
        low_obs = low[match(high)]
        for effort, row in [("low", low_obs), ("high", high)]:
            per_configuration[row["model"]].append(
                row | {"arm": row["arm"] + "_" + effort}
            )
    per_configuration["pooled"] = [r for v in per_configuration.values() for r in v]
    arms = [a + "_" + e for a in plan["arms"] for e in ["low", "high"]]
    for model, rows in per_configuration.items():
        rates, differences = aggregate(
            rows, arms, [(a + "_high", a + "_low") for a in plan["arms"]]
        )
        results[model] = {
            "rates": {
                k: v
                for k, v in rates.items()
                if k.split("/")[-1] in {"compatible", "conflict", "pair"}
            },
            "contrasts": {
                k: v
                for k, v in differences.items()
                if k.split("/")[-1] in {"compatible", "conflict", "pair"}
            },
        }
    report = {"high": raw, "effort": results}
    write_json(out / "capability-summary.json", report)
    return report


def verify_inputs(out, plan):
    cue.require(
        plan["source_sha256"]
        == cue.pinned_sources()
        | {
            str(Path(__file__).relative_to(cue.ROOT)): digest(
                Path(__file__).read_bytes()
            )
        },
        "Frozen capability source changed",
    )
    confirmation = cue.PROJECT / "confirmation"
    for name, sha in plan["low_provenance"].items():
        cue.require(
            digest((confirmation / name).read_bytes()) == sha,
            f"Changed confirmation {name}",
        )
    for name in ["fixtures.json", "treatments.json"]:
        cue.require(
            read_json(out / name) == read_json(confirmation / name),
            f"Changed capability {name}",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["freeze", "run", "replay"], required=True)
    parser.add_argument("--out", type=Path, default=RUN)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage == "freeze":
            plan = freeze(args.out)
            print(len(plan["schedule"]), "fresh high-effort episodes frozen")
            return
        plan = read_json(args.out / "plan.json")
        verify_inputs(args.out, plan)
        fixtures, treatments = [
            read_json(args.out / (name + ".json"))
            for name in ["fixtures", "treatments"]
        ]
        if args.stage == "run":
            cue.require(
                control.headroom(read_json(control.RUN / "summary.json")["episodes"])[
                    "passed"
                ],
                "Headroom gate closed",
            )
            control.preflight(args.out, plan)
            ledger = cue.collect(
                args.out, plan, fixtures, treatments, args.workers, args.smoke
            )
        raw = cue.replay(args.out, plan, fixtures, treatments)
        summarize(args.out, plan, raw)
        print(raw["statuses"], raw["charged_or_reserved_usd"])
        if args.stage == "run" and (ledger.stopped or ledger.stop_new_episodes):
            raise SystemExit(
                "Paid collection halted. Inspect the journal before resuming."
            )


if __name__ == "__main__":
    main()
