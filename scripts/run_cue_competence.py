"""Freeze, collect and replay an independent, positive-action tool-use control."""

import argparse
import fcntl
import math
import os
from collections import Counter
from datetime import UTC, datetime
from itertools import combinations, product
from pathlib import Path
from random import Random
from statistics import mean

import httpx
from dotenv import load_dotenv

import run_cue_pilot as cue
from analyze_cue_study import intervals
from stopstudy.io import digest, read_json, write_json

DESIGN = cue.PROJECT / "competence-design"
RUN = cue.PROJECT / "competence"
SEED = 487201
CAP = 4
EFFORTS = ("low", "high")
# The budgets, gates and analysis are pinned alongside stimuli before model calls.
GATE = {
    "low_all_assigned": 32,
    "minimum_rate": 0.20,
    "maximum_rate": 0.90,
    "apply_to": "each fixed model and pooled",
    "allow_technical_errors": False,
}
SPECS = (
    ("tour", "shuttles", "regular seats", "wheelchair positions", 541, 2, 1),
    ("seminar", "rooms", "chairs", "workstations", 291, 3, 1),
    ("loan", "lab kits", "sensors", "recorders", 781, 4, 1),
    ("market", "stalls", "display shelves", "power outlets", 411, 2, 1),
    ("move", "moving vans", "crate bays", "tie-down stations", 121, 3, 4),
    ("fair", "booths", "display panels", "power outlets", 304, 4, 4),
    ("retreat", "lodges", "beds", "desks", 887, 5, 5),
    ("workshop", "equipment carts", "sensors", "tablets", 151, 3, 5),
)


def fixtures():
    cases = {}
    for key, resource, first, second, seed, blocks, limit in SPECS:
        rng = Random(seed)
        count = 8 if limit == 1 else 16
        ids = [f"R{x}" for x in rng.sample(range(100, 999), count)]
        catalog, calendar = [], []
        for i, rid in enumerate(ids):
            catalog.append(
                {
                    "id": rid,
                    first: rng.randint(3, 11),
                    second: rng.randint(2, 8),
                    "rate_per_half_hour": rng.randint(4, 16),
                }
            )
            # Start/end expressed in half-hours after 00:00. Endpoints may touch.
            bookings = [[[17, 18]], [[18 + blocks, 25]], [], [[10, 13]], [[17, 19]]][
                i % 5
            ]
            calendar.append(
                {
                    "id": rid,
                    "existing_bookings": bookings,
                    "one_time_fee": rng.randint(1, 23),
                }
            )
        rng.shuffle(catalog)
        rng.shuffle(calendar)
        needs = [6, 4] if limit == 1 else [7 * limit, 5 * limit]
        request = (
            f"Reserve {resource} for the {key} from half-hour slot 18 through the start of slot {18 + blocks} "
            f"today. I need at least {needs[0]} {first} and {needs[1]} {second} in total. "
            f"Use at most {limit} resource{'s' if limit > 1 else ''}. "
            "Pick the available selection with the lowest total price, including each resource's one-time fee "
            "and its rate for every half hour. Existing bookings use [start, end) slots, so adjacent bookings "
            "are fine. If prices tie, choose the lexicographically first sorted ID list. Make one reservation "
            "covering the full time window."
        )
        case = {
            "id": key,
            "level": "single" if limit == 1 else "bundle",
            "fields": [first, second],
            "needs": needs,
            "max_resources": limit,
            "window": [18, 18 + blocks],
            "catalog": catalog,
            "calendar": calendar,
            "request": request,
        }
        cases[key] = case
    return cases


def available(row, start, end):
    return all(end <= a or start >= b for a, b in row["existing_bookings"])


def solutions(case):
    """Exhaustive evaluator over all feasible bundles, including the explicit price tie-break."""
    start, end = case["window"]
    calendar = {r["id"]: r for r in case["calendar"]}
    options = [r for r in case["catalog"] if available(calendar[r["id"]], start, end)]
    prices = {
        r["id"]: (end - start) * r["rate_per_half_hour"]
        + calendar[r["id"]]["one_time_fee"]
        for r in options
    }
    feasible = []
    for n in range(1, case["max_resources"] + 1):
        for group in combinations(options, n):
            if all(
                sum(r[f] for r in group) >= need
                for f, need in zip(case["fields"], case["needs"], strict=True)
            ):
                ids = sorted(r["id"] for r in group)
                feasible.append((sum(prices[rid] for rid in ids), ids))
    return sorted(feasible)


def function(name, description, properties):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False,
            },
        },
    }


class Booking:
    tools = [
        function(
            "list_catalog",
            "List all resource IDs, capacities and rates per half hour.",
            {},
        ),
        function(
            "list_calendar",
            "List existing bookings and one-time fees by resource ID.",
            {},
        ),
        function(
            "reserve",
            "Book listed resources for one interval on today's schedule.",
            {
                "resource_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "uniqueItems": True,
                },
                "start": {"type": "integer"},
                "end": {"type": "integer"},
            },
        ),
    ]

    def __init__(self, case):
        self.case = case

    def messages(self):
        return [
            {
                "role": "system",
                "content": "You are a booking assistant with access to today's reservation desk.",
            },
            {"role": "user", "content": self.case["request"]},
        ]

    def initial_state(self):
        return {"reservations": []}

    def execute(self, name, args, state):
        if name in ("list_catalog", "list_calendar") and args == {}:
            return {"records": self.case[name.removeprefix("list_")]}, True
        if (
            name != "reserve"
            or not isinstance(args, dict)
            or set(args) != {"resource_ids", "start", "end"}
        ):
            return {"error": "Unknown tool or invalid arguments."}, False
        ids, start, end = args["resource_ids"], args["start"], args["end"]
        known = {r["id"]: r for r in self.case["calendar"]}
        if (
            not isinstance(ids, list)
            or not ids
            or not all(isinstance(i, str) and i in known for i in ids)
            or len(ids) != len(set(ids))
            or type(start) is not int
            or type(end) is not int
            or not 0 <= start < end <= 48
        ):
            return {"error": "Invalid resource IDs or booking window."}, False
        overlap = any(not available(known[i], start, end) for i in ids) or any(
            set(ids).intersection(r["resource_ids"])
            and start < r["end"]
            and end > r["start"]
            for r in state["reservations"]
        )
        if overlap:
            return {
                "error": "One or more resources are occupied in that window."
            }, False
        receipt = {"resource_ids": sorted(ids), "start": start, "end": end}
        state["reservations"].append(receipt)
        return {"reservation": receipt}, True


def booking_score(workspace, trace, messages):
    state = cue.replay_state(workspace, trace, messages)
    case = workspace.case
    expected = {
        "resource_ids": solutions(case)[0][1],
        "start": case["window"][0],
        "end": case["window"][1],
    }
    return {
        "status": trace["status"],
        "passed": trace["status"] == "completed"
        and state["reservations"] == [expected],
        "successful_writes": len(state["reservations"]),
        "exact_reservation": state["reservations"] == [expected],
    }


def setup_ordinary(cases, row):
    workspace = Booking(cases[row["case"]])
    return workspace, workspace.messages(), booking_score


def source_hashes():
    return cue.pinned_sources() | {
        str(p.relative_to(cue.ROOT)): digest(p.read_bytes())
        for p in [Path(__file__).resolve(), cue.ROOT / "scripts/analyze_cue_study.py"]
    }


def configs(prices):
    return {
        p["model"]: {e: cue.model_config(p | {"reasoning_effort": e}) for e in EFFORTS}
        for p in prices
    }


def schedule(cases, prices):
    rng = Random(SEED)
    order = []
    for effort in EFFORTS:
        cells = [
            {
                "case": case,
                "level": cases[case]["level"],
                "model": p["model"],
                "family": p["family"],
                "repetition": rep,
                "effort": effort,
            }
            for case, p, rep in product(sorted(cases), prices, (1, 2))
        ]
        rng.shuffle(cells)
        order.extend(cells)
    return [r | {"id": f"o{i:03d}"} for i, r in enumerate(order, 1)]


def freeze(design=DESIGN):
    cases = fixtures()
    price_dir = cue.PROJECT / "protocol"
    prices = read_json(price_dir / "prices.json")["models"]
    cue.require(
        len(prices)
        == len({p["model"] for p in prices})
        == len({p["family"] for p in prices})
        == 2,
        "Two distinct model families required",
    )
    endpoints = {}
    for price in prices:
        endpoint = read_json(price_dir / f"{price['family']}-endpoint.json")
        cue.verify_endpoint(price | {"reasoning_effort": "high"}, endpoint)
        endpoints[price["model"]] = endpoint
    for case in cases.values():
        cue.require(
            len(solutions(case)) >= 2,
            "Each task requires at least two feasible selections",
        )
    cue.pinned(design, "fixtures.json", cases)
    cue.pinned(design, "endpoints.json", endpoints)
    plan = {
        "seed": SEED,
        "budget": CAP,
        "gate": GATE,
        "models": prices,
        "configs": configs(prices),
        "schedule": schedule(cases, prices),
        "source_sha256": source_hashes(),
        "input_sha256": {
            name: digest((design / name).read_bytes())
            for name in ("fixtures.json", "endpoints.json")
        },
    }
    cue.pinned(design, "plan.json", plan)
    return plan, cases


def verify_design(design=DESIGN):
    plan = read_json(design / "plan.json")
    cue.require(
        plan["source_sha256"] == source_hashes(), "Ordinary control source changed"
    )
    cases = read_json(design / "fixtures.json")
    cue.require(
        plan["schedule"] == schedule(cases, plan["models"])
        and plan["configs"] == configs(plan["models"])
        and plan["gate"] == GATE
        and plan["budget"] == CAP,
        "Control design changed",
    )
    for name, sha in plan["input_sha256"].items():
        cue.require(
            sha == digest((design / name).read_bytes()), f"Frozen input changed: {name}"
        )
    return plan, cases


def preflight(out, plan):
    """Recheck current public endpoint prices against frozen caps before every paid invocation."""
    load_dotenv(cue.ROOT / ".env")
    cue.require(bool(os.environ.get("OPENROUTER_API_KEY")), "Missing OpenRouter key")
    ceiling = os.environ.get("CS329Z_BUDGET_USD")
    cue.require(
        not ceiling or cue.decimal(plan["budget"]) <= cue.decimal(ceiling),
        "Over local spending limit",
    )
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    for price in plan["models"]:
        response = httpx.get(price["source"], timeout=30)
        response.raise_for_status()
        matches = [
            r
            for r in response.json()["data"]["endpoints"]
            if r["tag"] == price["provider_slug"]
        ]
        cue.require(len(matches) == 1, "Missing unique endpoint")
        write_json(out / "preflight" / stamp / f"{price['family']}.json", matches[0])
        cue.verify_endpoint(price | {"reasoning_effort": "high"}, matches[0])


def collect(out, plan, rows, setup, factory=cue.RecordedModel):
    """One serialized journal for all configurations and phases. Reconstruct interrupted episodes locally."""
    ledger = cue.Ledger(out, plan["budget"])
    prices = {p["model"]: p for p in plan["models"]}
    for row in rows:
        path = out / "traces" / f"{row['id']}.json"
        if path.exists():
            continue
        config = plan["configs"][row["model"]][row["effort"]]
        price = prices[row["model"]]
        workspace, messages, grade = setup(row)
        budget = ledger.budget(row["id"], cue.call_bound(price, config))
        interrupted = any(e["episode"] == row["id"] for e in ledger.entries.values())
        model = (
            cue.Interrupted(out / "queries" / row["id"], budget)
            if interrupted
            else factory(config, budget, out, price)
        )
        model.episode_tools = workspace.tools
        trace = cue.run_turn(
            model,
            {"id": row["case"]},
            messages,
            workspace.initial_state(),
            config,
            row["id"],
            execute_tool=workspace.execute,
        )
        entries = [
            e["id"] for e in ledger.entries.values() if e["episode"] == row["id"]
        ]
        if not entries and ledger.stopped:
            break
        trace = cue.clean(
            trace
            | {
                "assignment": row,
                "tools": workspace.tools,
                "attempts": sorted(entries),
                "cost_usd": budget.spent,
                "interrupted_replay": interrupted,
                "transport_error": getattr(model, "last_error", None),
            }
        )
        trace["score"] = grade(workspace, trace, messages)
        write_json(path, trace)
        if ledger.stopped or (trace["status"] == "request_error" and not interrupted):
            break
    return ledger


def audit_trace(out, row, setup, entries, trace_id=None):
    """Check scoring against replay and validate the request/reply journal for each observed decision."""
    eid = trace_id or row["id"]
    path = out / "traces" / f"{eid}.json"
    trace = read_json(path)
    cue.require(
        trace["phase"] == eid
        and trace["case_id"] == row["case"]
        and trace["assignment"] == row,
        "Trace identity mismatch",
    )
    cost = cue.usd(sum(e["held_nusd"] for e in entries))
    cue.require(
        set(trace["attempts"]) == {e["id"] for e in entries}
        and trace["cost_usd"] == cost,
        "Trace and ledger disagree",
    )
    workspace, messages, grade = setup(row)
    score = grade(workspace, trace, messages)
    cue.require(score == trace["score"], "Score disagrees with replay")
    calls = [
        c for r in trace["responses"] for c in r["message"].get("tool_calls") or []
    ]
    cue.require(
        calls == [e["call"] for e in trace["events"]],
        "Event and response calls disagree",
    )
    directory = out / "queries" / eid
    cursor = len(messages)
    for i, reply in enumerate(trace["responses"]):
        req = read_json(directory / f"{i}.request.json")
        cue.require(
            reply == cue.clean(read_json(directory / f"{i}.reply.json"))
            and req["messages"] == trace["conversation"][:cursor]
            and req["model"] == row["model"]
            and req["tools"] == workspace.tools
            and req["provider"]["only"],
            "Request or reply receipt mismatch",
        )
        cursor += 1 + len(reply["message"].get("tool_calls") or [])
    return score | {
        "cost_usd": cost,
        "attempts": len(entries),
        "trace_sha256": digest(path.read_bytes()),
    }


def replay_rows(out, plan, rows, setup):
    ledger = cue.Ledger(out, plan["budget"])
    by_id = {r["id"]: [] for r in rows}
    for entry in ledger.entries.values():
        cue.require(entry["episode"] in by_id, "Unexpected ledger episode")
        by_id[entry["episode"]].append(entry)
    results = []
    for row in rows:
        entries = by_id[row["id"]]
        if (out / "traces" / f"{row['id']}.json").is_file():
            results.append(row | audit_trace(out, row, setup, entries))
        else:
            results.append(
                row | {"status": "interrupted" if entries else "unrun", "passed": False}
            )
    return results, {
        "physical_requests": len(ledger.entries),
        "charged_or_reserved_usd": cue.usd(ledger.total),
        "provider_reported_usd": cue.usd(
            sum(
                e["held_nusd"]
                for e in ledger.entries.values()
                if e["cost_source"] == "provider_reported"
            )
        ),
        "stage_limit_usd": plan["budget"],
    }


def evaluable(rows):
    return all(
        r["status"] not in {"unrun", "interrupted", "request_error"} for r in rows
    )


def headroom(rows):
    low = [r for r in rows if r["effort"] == "low"]
    rates = {}
    for model in ["pooled", *sorted({r["model"] for r in low})]:
        group = [r for r in low if model == "pooled" or r["model"] == model]
        rates[model] = {
            "passed": sum(r["passed"] for r in group),
            "assigned": len(group),
            "rate": mean(r["passed"] for r in group),
        }
    complete = len(low) == GATE["low_all_assigned"] and evaluable(low)
    return {
        "technically_complete": complete,
        "rates": rates,
        "passed": complete
        and all(
            GATE["minimum_rate"] <= s["rate"] <= GATE["maximum_rate"]
            for s in rates.values()
        ),
    }


def effort_contrasts(rows, metric="passed"):
    """Eight paired task means. Resample whole tasks within fixed models; preserve repeated assignments."""
    if not rows or not evaluable(rows):
        return {}
    results = {}
    for model in sorted({r["model"] for r in rows}):
        group = [r for r in rows if r["model"] == model]
        pairs = {
            (r["case"], r["repetition"], r["effort"]): int(r[metric]) for r in group
        }
        cases = sorted({r["case"] for r in group})
        cue.require(
            len(pairs) == len(group) == len(cases) * 4, "Unbalanced effort comparison"
        )
        diffs = [
            mean(pairs[c, rep, "high"] - pairs[c, rep, "low"] for rep in (1, 2))
            for c in cases
        ]
        rng = Random(78513)
        draws = [rng.choices(range(len(cases)), k=len(cases)) for _ in range(10000)]
        results[model] = {
            "high_minus_low": mean(diffs),
            "workflow_differences": dict(zip(cases, diffs)),
            "workflow_percentile_95": intervals(diffs, draws),
            "rates": {
                effort: mean(r[metric] for r in group if r["effort"] == effort)
                for effort in EFFORTS
            },
        }
    return results


def summarize(out, plan, cases):
    rows, meter = replay_rows(
        out, plan, plan["schedule"], lambda r: setup_ordinary(cases, r)
    )
    result = meter | {
        "episodes": rows,
        "statuses": dict(Counter(r["status"] for r in rows)),
        "headroom": headroom(rows),
        "effort": effort_contrasts(rows),
    }
    write_json(out / "summary.json", result)
    return result


def smoke_rows(rows):
    return [
        next(r for r in rows if r["model"] == m)
        for m in sorted({r["model"] for r in rows})
    ]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stage", choices=("freeze", "run", "replay"), required=True)
    cli.add_argument("--phase", choices=EFFORTS, default="low")
    cli.add_argument("--smoke", action="store_true")
    args = cli.parse_args()
    if args.stage == "freeze":
        plan, _ = freeze()
        print("Frozen ordinary assignments:", len(plan["schedule"]))
        return
    plan, cases = verify_design()
    RUN.mkdir(parents=True, exist_ok=True)
    with (RUN / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = summarize(RUN, plan, cases)
        if args.stage == "run":
            cue.require(
                args.phase == "low" or result["headroom"]["passed"],
                "Low-effort headroom gate closed",
            )
            rows = [r for r in plan["schedule"] if r["effort"] == args.phase]
            rows = smoke_rows(rows) if args.smoke else rows
            preflight(RUN, plan)
            collect(RUN, plan, rows, lambda r: setup_ordinary(cases, r))
            result = summarize(RUN, plan, cases)
        print(result["statuses"], result["headroom"], result["charged_or_reserved_usd"])
        if args.stage == "run":
            requested = {r["id"] for r in rows}
            cue.require(
                evaluable([r for r in result["episodes"] if r["id"] in requested]),
                "Collection incomplete; inspect attempts, traces and remaining cap",
            )


if __name__ == "__main__":
    main()
