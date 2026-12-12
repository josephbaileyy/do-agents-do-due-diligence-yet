"""Post hoc high-price candidate-only control for the sequential development pilot."""

import argparse
import fcntl
from pathlib import Path
from random import Random

import run_sequential_development as pilot
from dotenv import load_dotenv
from run_cue_pilot import Ledger, live_preflight, usd
from run_discretion_evidence import pinned
from stopstudy.io import digest, read_json, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    live = parser.parse_args().run
    primary = pilot.OUT
    pilot.OUT = pilot.PROJECT / "sequential-price-control"
    pilot.OUT.mkdir(exist_ok=True)
    cases, plan = pilot.study()
    assert plan == read_json(primary / "plan.json")
    rows = [
        r | {"id": r["id"] + "h", "cost": 0.3}
        for r in plan["rows"]
        if r["form"] == "joint" and r["arm"] == "candidates"
    ]
    Random(492).shuffle(rows)
    cap = 2.0
    with (pilot.OUT / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        pinned(
            pilot.OUT,
            "plan.json",
            {
                "rows": rows,
                "cap": cap,
                "source": digest(Path(__file__).read_bytes()),
                "parent_plan": digest((primary / "plan.json").read_bytes()),
                "reason": "After viewing low-price outcomes, test whether candidate naming suffices for high-price stopping.",
            },
        )
        ledger = Ledger(pilot.OUT, cap)
        if live:
            load_dotenv(pilot.ROOT / ".env")
            prior = read_json(pilot.PROJECT / "learning-follow-up-spending.json")
            primary_cost = usd(Ledger(primary, pilot.CAP).total)
            assert primary_cost + cap <= pilot.CAP
            assert prior["charged_or_reserved_usd"] + primary_cost + cap <= 30
            live_preflight(plan["models"])
        results = [
            pilot.evaluate(r, cases[r["case"]], plan, ledger, live) for r in rows
        ]
        write_json(
            pilot.OUT / "results.json",
            {
                "rows": results,
                "requests": len(ledger.entries),
                "charged_or_reserved_usd": usd(ledger.total),
            },
        )
        print(len(results), len(ledger.entries), usd(ledger.total))


if __name__ == "__main__":
    main()
