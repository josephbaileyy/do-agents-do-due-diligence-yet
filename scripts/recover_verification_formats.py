"""Replay unambiguous declared options and finish missing histories from the frozen study."""

import argparse
import fcntl
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

import run_verification_models as original
from compare_diva_workspace import load_policy
from diligence_spending import audit
from dotenv import load_dotenv
from run_cue_pilot import Ledger, RecordedModel, call_bound, live_preflight, usd
from run_discretion_evidence import pinned
from run_stage_separated import refresh

from stopstudy.io import digest, read_json, write_json

OUT = original.PROJECT / "verification-format-recovery"
PROTOCOL = original.PROJECT / "protocol/verification-format-recovery.md"
CAP = 3
OPTION = r"(?:[A-E]|HOLD|EXECUTE)"
PERCENT = r"\d+(?:\.\d+)?\s*%?"


def canonical_response(value, grammar):
    lines = value.splitlines()
    first = next((line.strip() for line in lines if line.strip()), "")
    plain = first.strip("*` ")
    if re.fullmatch(grammar, plain, re.IGNORECASE):
        return plain
    marked = re.findall(rf"\*\*({grammar})\*\*|`({grammar})`", first, re.IGNORECASE)
    return next(iter(filter(None, marked[0]))) if len(marked) == 1 else value


def room_in_budget():
    current = audit(original.PROJECT)["stages"]
    previous = read_json(original.PROJECT / "learning-follow-up-spending.json")[
        "stages"
    ]
    used = {
        stage: max(
            current.get(stage, {}).get("charged_or_reserved_usd", 0),
            previous.get(stage, {}).get("charged_or_reserved_usd", 0),
        )
        for stage in (current.keys() | previous.keys()) - {OUT.name}
    }
    execution = original.PROJECT / "execution-information"
    if (execution / "plan.json").exists() and not (
        execution / "analysis.json"
    ).exists():
        used[execution.name] = read_json(execution / "plan.json")["budget"]
    if sum(used.values()) + CAP > 30:
        raise ValueError(
            "Active stage budgets and this recovery would exceed the project cap"
        )
    return used


class Responses:
    def __init__(self, plan, ledger, live):
        self.plan, self.ledger, self.live = plan, ledger, live
        self.prices = {price["model"]: price for price in plan["models"]}
        self.stats = Counter()

    def __call__(self, key, model, messages):
        archived = original.OUT / "nodes" / f"{key}.json"
        path = OUT / "nodes" / f"{key}.json"
        sha = digest(str(messages))
        if archived.exists():
            saved = read_json(archived)
            self.stats["original"] += 1
        elif path.exists():
            saved = read_json(path)
            self.stats["additional"] += 1
        else:
            if not self.live:
                raise FileNotFoundError(path)
            if self.ledger.local[key] or self.ledger.stopped:
                raise RuntimeError(f"Interrupted provider request at {key}")
            cfg, price = self.plan["configs"][model], self.prices[model]
            transport = RecordedModel(
                cfg, self.ledger.budget(key, call_bound(price, cfg)), OUT, price
            )
            transport.episode_tools = []
            started = time.monotonic()
            reply, meta = transport.query(
                messages, f"{key}/0", cfg["turn_cost_cap_usd"]
            )
            saved = {
                "request_sha256": sha,
                "content": reply.get("content") or "",
                "finish_reason": meta["finish_reason"],
                "usage": meta["usage"],
                "elapsed_seconds": round(time.monotonic() - started, 6),
            }
            write_json(path, saved)
            self.stats["additional"] += 1
        assert saved["request_sha256"] == sha, key
        grammar = PERCENT if key.startswith("p") else OPTION
        content = canonical_response(saved["content"], grammar)
        if content != saved["content"]:
            self.stats["first_line_normalizations"] += 1
        return saved | {"content": content}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, choices=("freeze", "run", "replay"))
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=8)
    args = parser.parse_args()
    parent = read_json(original.OUT / "plan.json")
    assert parent["source_sha256"] == digest(Path(original.__file__).read_bytes())
    assert parent["fixture_sha256"] == digest(original.FIXTURES.read_bytes())
    pins = {
        "source": digest(Path(__file__).read_bytes()),
        "protocol": digest(PROTOCOL.read_bytes()),
        "original_plan": digest((original.OUT / "plan.json").read_bytes()),
        "strict_results": digest((original.OUT / "results.json").read_bytes()),
        "cap": CAP,
        "configs": parent["configs"],
    }
    OUT.mkdir(exist_ok=True)
    with (OUT / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage == "freeze" and not (OUT / "plan.json").exists():
            prices, endpoints = refresh(parent["models"])
            pinned(OUT, "endpoints.json", endpoints)
            pinned(OUT, "plan.json", pins | {"models": prices})
        plan = read_json(OUT / "plan.json")
        assert {key: plan[key] for key in pins} == pins
        if args.stage == "freeze":
            print("Froze response normalization against the unchanged original plan")
            return
        live = args.stage == "run"
        if live:
            load_dotenv(original.ROOT / ".env")
            reserved = room_in_budget()
            live_preflight(plan["models"])
        ledger = Ledger(OUT, CAP)
        cases = original.load_cases()
        query = Responses(plan, ledger, live)
        with ThreadPoolExecutor(max_workers=args.workers) as workers:
            direct = list(
                workers.map(
                    partial(original.direct_policy, cases, query), parent["direct"]
                )
            )
            estimates = list(
                workers.map(
                    partial(original.elicit, cases, query), parent["elicitation"]
                )
            )
        policy_step, _ = load_policy(args.upstream.resolve())
        results = direct + original.evaluate_diva(cases, estimates, policy_step)
        write_json(
            OUT / "results.json", {"elicitation": estimates, "policies": results}
        )
        write_json(
            OUT / "analysis.json",
            {
                "cells": original.metrics(results),
                "contrasts": original.contrasts(results),
            },
        )
        if live:
            write_json(
                OUT / "spending.json",
                {
                    "other_stage_bounds_at_launch": reserved,
                    "stage_usd": usd(ledger.total),
                },
            )
        print(
            len(direct),
            "direct policies;",
            len(results) - len(direct),
            "DIVA policies;",
            len(ledger.entries),
            "additional requests",
        )


if __name__ == "__main__":
    main()
