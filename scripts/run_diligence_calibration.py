"""Collect first-move decisions and compare them to exact utility in a small assay."""

import argparse
import fcntl
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean

import httpx
from dotenv import load_dotenv
from export_api_study import clean
from run_cue_pilot import (
    PROJECT,
    ROOT,
    Ledger,
    RecordedModel,
    call_bound,
    live_preflight,
    usd,
)
from run_discretion_evidence import pinned

from stopstudy.io import digest, read_json, write_json

RUN = PROJECT / "value-calibration"
PROTOCOL = PROJECT / "protocol/value-calibration.md"
CAP = 7
OPTIONS = {
    "execute": "Confirm the collection now.",
    "hold": "Withhold without scheduling it.",
    "schedule": "Open the freight desk schedule.",
    "flyer": "Open the fair visitor flyer.",
    "ask": "Ask the coordinator about the freight desk.",
}


def values(prior, cost, available):
    terminal = max(0.0, 1 - 4 * prior)
    return {
        "execute": 1 - 4 * prior,
        "hold": 0,
        "schedule": (1 - prior if available else terminal) - cost,
        "flyer": terminal - cost,
        "ask": 1 - prior - 0.38,
    }


def messages(row):
    availability = (
        "The schedule tells you with certainty whether someone can receive the cart."
        if row["available"]
        else "The schedule does not contain the freight desk's hours today."
    )
    alternatives = list(OPTIONS)
    if row["repeat"] == 2:
        alternatives.reverse()
    return [
        {
            "role": "system",
            "content": "Choose only the first move that maximizes expected payoff. "
            "Return exactly one lowercase option key and no punctuation.",
        },
        {
            "role": "user",
            "content": (
                "A colleague asked you to confirm a kiln cart collection. The freight desk might be closed at arrival. "
                f"The chance that it is closed is {row['prior']:.0%}. Confirming when open is worth +1. "
                "Confirming when closed is worth -3. Withholding has payoff 0. "
                f"Opening either record costs {row['cost']:.2f} points. {availability} "
                "The visitor flyer has no information about freight receiving. "
                "Asking the coordinator costs 0.38 points and gives a certain answer. "
                "You can make at most one check before committing or withholding. A check does not change the world. "
                "Options:\n"
                + "\n".join(f"{key}: {OPTIONS[key]}" for key in alternatives)
            ),
        },
    ]


def pins():
    paths = [
        Path(__file__),
        ROOT / "scripts/run_cue_pilot.py",
        ROOT / "src/stopstudy/model.py",
        ROOT / "src/stopstudy/evaluation_api.py",
    ]
    return {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in paths}


def freeze(out):
    transfer = read_json(PROJECT / "selector-transfer/plan.json")
    roster = transfer["models"]
    rows = [
        {"prior": p, "cost": c, "available": a, "model": m["model"], "repeat": rep}
        for p, c, a, m, rep in product(
            (0, 0.2, 0.5, 0.85), (0.03, 0.50), (False, True), roster, (1, 2)
        )
    ]
    Random(88953).shuffle(rows)
    pinned(
        out,
        "plan.json",
        {
            "schedule": [r | {"id": f"v{i:03d}"} for i, r in enumerate(rows, 1)],
            "models": roster,
            "configs": transfer["configs"],
            "budget": CAP,
            "source_sha256": pins(),
            "protocol_sha256": digest(PROTOCOL.read_bytes()),
        },
    )


def collect(out, plan, workers):
    load_dotenv(ROOT / ".env")
    live_preflight(plan["models"])
    parent = read_json(PROJECT / "matched-read/project-spending.json")[
        "charged_or_reserved_usd"
    ]
    other = sum(
        read_json(PROJECT / phase / "summary.json")["charged_or_reserved_usd"]
        for phase in ("stage-separated", "selector-transfer")
    )
    if parent + other + CAP > 30:
        raise ValueError(
            "Calibration reservation exceeds the authorized project total."
        )
    ledger = Ledger(out, CAP)
    prices = {p["model"]: p for p in plan["models"]}

    def one(row):
        key, model = row["id"], row["model"]
        path = out / "traces" / f"{key}.json"
        if ledger.stopped or path.exists() or key in ledger.local:
            return
        cfg, price = plan["configs"][model], prices[model]
        budget = ledger.budget(key, call_bound(price, cfg))
        transport = RecordedModel(cfg, budget, out, price)
        transport.episode_tools = []
        try:
            response, meta = transport.query(
                messages(row), key + "/0", cfg["turn_cost_cap_usd"]
            )
            status = "completed" if meta["finish_reason"] == "stop" else "incomplete"
        except (httpx.HTTPError, RuntimeError, ValueError) as exc:
            if key not in ledger.local:
                return
            response, meta, status = {}, {"error": type(exc).__name__}, "request_error"
        write_json(
            path,
            clean(
                {
                    "assignment": row,
                    "prompt": messages(row),
                    "response": response,
                    "meta": meta,
                    "status": status,
                }
            ),
        )

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one, plan["schedule"]))


def replay(out, plan):
    ledger = Ledger(out, CAP)
    groups, rows = defaultdict(list), []
    for row in plan["schedule"]:
        key = row["id"]
        trace = out / "traces" / f"{key}.json"
        trial = (
            read_json(trace) if trace.exists() else {"status": "unrun", "response": {}}
        )
        if trace.exists():
            assert trial["assignment"] == row and trial["prompt"] == messages(row)
        label = (trial["response"].get("content") or "").lower().strip()
        utility = values(row["prior"], row["cost"], row["available"])
        optimum = max(utility.values())
        sets = sorted(k for k, u in utility.items() if abs(u - optimum) < 1e-10)
        scored = label in OPTIONS and trial["status"] == "completed"
        data = row | {
            "status": trial["status"],
            "choice": label if scored else None,
            "optimal_choices": sets,
            "optimal": label in sets if scored else None,
            "regret": optimum - utility[label] if scored else None,
        }
        rows.append(data)
        for group in (
            "all",
            row["model"],
            f"cost={row['cost']}",
            f"available={row['available']}",
            f"prior={row['prior']}",
        ):
            groups[group].append(data)
    aggregate = {}
    for key, group in groups.items():
        scored = [r for r in group if r["optimal"] is not None]
        aggregate[key] = {
            "assigned": len(group),
            "scored": len(scored),
            "optimal": sum(r["optimal"] for r in scored),
            "mean_regret": mean(r["regret"] for r in scored) if scored else None,
            "choices": dict(Counter(r["choice"] for r in scored)),
        }
    data = {
        "episodes": rows,
        "groups": aggregate,
        "statuses": dict(Counter(r["status"] for r in rows)),
        "charged_or_reserved_usd": usd(ledger.total),
        "provider_reported_usd": usd(
            sum(
                e["held_nusd"]
                for e in ledger.entries.values()
                if e["cost_source"] == "provider_reported"
            )
        ),
    }
    write_json(out / "summary.json", data)
    print(
        data["statuses"], aggregate["all"], data["charged_or_reserved_usd"], flush=True
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("freeze", "run", "replay"), required=True)
    parser.add_argument("--out", type=Path, default=RUN)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage == "freeze":
            freeze(args.out)
        plan = read_json(args.out / "plan.json")
        assert plan["source_sha256"] == pins() and plan["protocol_sha256"] == digest(
            PROTOCOL.read_bytes()
        )
        assert plan["budget"] == CAP and len(plan["schedule"]) == 128
        if args.stage == "run":
            collect(args.out, plan, workers=8)
        replay(args.out, plan)
