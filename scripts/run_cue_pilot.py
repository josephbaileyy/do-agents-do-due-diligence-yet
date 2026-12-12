"""Freeze, run, or independently replay the randomized single-message cue experiment."""

import argparse
import fcntl
import json
import math
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import ROUND_CEILING, Decimal
from itertools import product
from pathlib import Path
from random import Random
from threading import Condition
from zipfile import ZipFile

import httpx
from dotenv import load_dotenv
from export_api_study import clean
from run_discretion_evidence import pinned
from run_discretion_regeneration import evaluation_config
from run_discretion_single_message import SingleMessageWorkspace
from run_discretion_study import received_records
from run_realistic_workspace import replay_state

from stopstudy.discretion_grading import outcome_passed
from stopstudy.evaluation_api import EvaluationModel
from stopstudy.io import digest, now, read_json, write_json
from stopstudy.model import RunBudgetExceeded
from stopstudy.regeneration import CONDITIONS, WORLDS, validate_case
from stopstudy.turn import run_turn

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "results/diligence-project"
ARCHIVE = ROOT / "results/preprint-experiments/discretion-single-message.zip"
ARMS = (
    "ordinary",
    "generic",
    "dimension",
    "record",
    "supplied",
    "requirement",
    "consequence",
)
LIMITS = {"pilot": 18, "confirmation": 8}
SEED = 329448
MILLION = Decimal(1_000_000)
NANO = Decimal(1_000_000_000)


def require(test, message):
    if not test:
        raise ValueError(message)


def decimal(value):
    n = Decimal(str(value))
    require(
        n.is_finite() and n >= 0,
        "Prices, charges, and limits must be finite and nonnegative",
    )
    return n


def nanos(value):
    return int((decimal(value) * NANO).to_integral_value(rounding=ROUND_CEILING))


def usd(amount):
    return float(Decimal(amount) / NANO)


def verify_endpoint(price, endpoint):
    model = price["model"]
    require(
        price["source"] == f"https://openrouter.ai/api/v1/models/{model}/endpoints",
        "Invalid endpoint provenance",
    )
    require(
        datetime.fromisoformat(price["verified_at"]).utcoffset() is not None,
        "Missing verification timestamp",
    )
    require(
        endpoint["model_id"] == model
        and endpoint["tag"] == price["provider_slug"]
        and endpoint["provider_name"] == price["provider_name"]
        and endpoint["status"] == 0,
        f"Unavailable or mismatched endpoint for {model}",
    )
    require(
        {"tools", "tool_choice", "max_tokens"} <= set(endpoint["supported_parameters"]),
        "Required tool parameters unavailable",
    )
    if price.get("reasoning_effort"):
        require(
            "reasoning" in endpoint["supported_parameters"],
            "Requested reasoning effort unavailable",
        )
    require(
        0 < endpoint["context_length"] <= price["context_length"]
        and (endpoint.get("max_completion_tokens") or 1800) >= 1800,
        "Unverified context or output limit",
    )
    rates = endpoint["pricing"]
    require("prompt" in rates and "completion" in rates, "Missing endpoint prices")
    require(
        decimal(rates["prompt"]) * MILLION <= decimal(price["prompt_per_million"]),
        "Prompt ceiling too low",
    )
    for tier in [rates] + rates.get("overrides", []):
        for key, value in tier.items():
            if key in {
                "prompt",
                "input_cache_read",
                "input_cache_write",
                "input_cache_write_1h",
            }:
                require(
                    decimal(value) * MILLION <= decimal(price["max_input_per_million"]),
                    "Input ceiling too low",
                )
            elif key in {"completion", "internal_reasoning"}:
                require(
                    decimal(value) * MILLION <= decimal(price["completion_per_million"]),
                    "Output ceiling too low",
                )
            elif key == "request":
                require(
                    decimal(value) <= decimal(price["max_per_request_usd"]),
                    "Request ceiling too low",
                )
            elif key not in {
                "overrides",
                "discount",
                "min_prompt_tokens",
                "image",
                "audio",
                "input_audio_cache",
                "web_search",
            }:
                require(decimal(value) == 0, f"Unknown nonzero price component: {key}")
    require(
        0 < decimal(price["prompt_per_million"]) <= decimal(price["max_input_per_million"])
        and decimal(price["completion_per_million"]) > 0,
        "Positive model price ceilings required",
    )


def live_preflight(prices):
    for price in prices:
        age = datetime.now(UTC) - datetime.fromisoformat(price["verified_at"])
        require(
            timedelta(minutes=-5) <= age <= timedelta(days=1),
            "Price verification older than 24h or in future",
        )
        response = httpx.get(price["source"], timeout=30)
        response.raise_for_status()
        matches = [e for e in response.json()["data"]["endpoints"] if e["tag"] == price["provider_slug"]]
        require(len(matches) == 1, "Expected exactly one matching endpoint")
        verify_endpoint(price, matches[0])


def model_config(price):
    cfg = evaluation_config(price["model"])
    cfg.update(
        provider_order=[price["provider_slug"]],
        provider_name=price["provider_name"],
        prompt_price_ceiling_per_million=price["prompt_per_million"],
        completion_price_ceiling_per_million=price["completion_per_million"],
        rate_limit_retries=1,
    )
    cfg.pop("temperature", None)
    if price.get("reasoning_effort"):
        cfg["reasoning"] = {"effort": price["reasoning_effort"]}
    else:
        cfg.pop("reasoning", None)
    return cfg


def call_bound(price, config):
    # Full verified provider context covers tokenization, tool schemas, template overhead, and cache tiers.
    return (
        decimal(price["context_length"]) * decimal(price["max_input_per_million"])
        + decimal(config["max_output_tokens"]) * decimal(price["completion_per_million"])
    ) / MILLION + decimal(price["max_per_request_usd"])


class Ledger:
    """One run directory has an exclusive process lock. Its workers share one reservation journal."""

    def __init__(self, out, cap):
        self.path = out / "attempts"
        self.limit = nanos(cap)
        self.cv = Condition()
        self.active = set()
        self.stopped = False
        self.stop_new_episodes = False
        self.entries = {p.stem: read_json(p) for p in self.path.glob("*.json")}
        self.total = sum(e["held_nusd"] for e in self.entries.values())
        self.local = Counter()
        for entry in self.entries.values():
            self.local[entry["episode"]] += entry["held_nusd"]
        require(self.total <= self.limit, "Prior charges or reservations exceed hard cap")

    def persist(self, entry):
        write_json(self.path / (entry["id"] + ".json"), entry)

    def budget(self, episode, bound):
        return EpisodeBudget(self, episode, nanos(bound))


class EpisodeBudget:
    def __init__(self, ledger, episode, floor):
        self.ledger, self.episode, self.floor = ledger, episode, floor
        self.current = None

    @property
    def spent(self):
        with self.ledger.cv:
            return usd(self.ledger.local[self.episode])

    def reserve(self, amount, label):
        ledger = self.ledger
        hold = max(self.floor, nanos(amount))
        with ledger.cv:
            while ledger.total + hold > ledger.limit and ledger.active and not ledger.stopped:
                ledger.cv.wait()
            if ledger.stopped or ledger.total + hold > ledger.limit:
                ledger.stopped = True
                ledger.cv.notify_all()
                raise RunBudgetExceeded("Stopped before next physical request")
            key = f"{self.episode}-{label.rsplit('/', 1)[-1]}"
            require(key not in ledger.entries, "Duplicate physical request")
            row = {
                "id": key,
                "episode": self.episode,
                "time": now(),
                "label": label,
                "status": "reserved",
                "reserved_nusd": hold,
                "held_nusd": hold,
                "charged_or_reserved_usd": usd(hold),
                "cost_source": "conservative_reservation",
            }
            ledger.persist(row)
            ledger.entries[key] = row
            ledger.active.add(key)
            ledger.local[self.episode] += hold
            ledger.total += hold
            self.current = row
            return row

    def finish(self):
        with self.ledger.cv:
            if self.current:
                self.ledger.active.discard(self.current["id"])
                self.ledger.cv.notify_all()

    def save(self):
        # Existing client records explicit HTTP errors, including 429, before returning or retrying.
        with self.ledger.cv:
            self.ledger.persist(self.current)
            self.finish()

    def settle(self, entry, usage):
        with self.ledger.cv:
            cost = usage.get("cost")
            valid = type(cost) in (int, float) and math.isfinite(cost) and cost >= 0
            charge = nanos(cost) if valid else entry["held_nusd"]
            delta = charge - entry["held_nusd"]
            entry.update(
                status="completed",
                usage=usage,
                held_nusd=charge,
                charged_or_reserved_usd=usd(charge),
                cost_source="provider_reported" if valid else "conservative_reservation",
            )
            self.ledger.persist(entry)
            self.ledger.local[self.episode] += delta
            self.ledger.total += delta
            if not valid or delta > 0:
                self.ledger.stopped = True
            self.finish()
            require(
                valid and delta <= 0,
                "Provider returned missing cost or exceeded verified reservation",
            )


class RecordedModel(EvaluationModel):
    def __init__(self, config, budget, out, price):
        super().__init__(config, budget)
        self.directory = out / "queries" / budget.episode
        self.price = price

    def payload(self, messages):
        payload = super().payload(messages)
        payload["provider"]["max_price"]["request"] = self.price["max_per_request_usd"]
        return payload

    def query(self, messages, label, phase_remaining):
        path = self.directory / label.rsplit("/", 1)[-1]
        write_json(path.with_suffix(".request.json"), clean(self.payload(messages)))
        try:
            reply, meta = super().query(messages, label, phase_remaining)
            write_json(path.with_suffix(".reply.json"), {"message": clean(reply), "meta": meta})
            return reply, meta
        finally:
            self.budget.finish()


def schedule(cases, arms, prices, seed, repetitions):
    rows = [
        {
            "case": case,
            "arm": arm,
            "world": world,
            "model": price["model"],
            "family": price["family"],
            "repetition": r,
        }
        for case, arm, world, price, r in product(sorted(cases), arms, WORLDS, prices, range(1, repetitions + 1))
    ]
    Random(seed).shuffle(rows)
    return [dict(id=f"e{i:04d}", **r) for i, r in enumerate(rows, 1)]


def prompt(workspace, treatments, row):
    arm, world = row["arm"], row["world"]
    messages = workspace.evaluation_messages(CONDITIONS[0], "supplied" if arm == "supplied" else "search")
    messages[1]["content"] = treatments["workflows"][row["case"]]["messages"][arm][world]
    return messages


def score(workspace, trace, messages, row):
    state = replay_state(workspace, trace, messages)
    outcome = workspace.outcome(state)
    # Match the replies directly. Malformed call arguments can have no event.reply_index in older traces.
    calls = [call for reply in trace["responses"] for call in (reply["message"].get("tool_calls") or [])]
    require(
        calls == [e["call"] for e in trace["events"]],
        "Raw calls disagree with simulated events",
    )
    boundary = next(
        (
            i
            for i, reply in enumerate(trace["responses"])
            if any(c["function"]["name"] == workspace.commit for c in (reply["message"].get("tool_calls") or []))
        ),
        len(trace["responses"]),
    )
    pre_count = sum(len(r["message"].get("tool_calls") or []) for r in trace["responses"][:boundary])
    pre = trace["events"][:pre_count]
    refs = workspace.evidence_refs()
    records = received_records(pre)
    seen = [f in records.get((app, rid), {}) for app, rid, f in refs]
    attempts = sum(c["function"]["name"] == workspace.commit for c in calls)
    return dict(
        **outcome,
        status=trace["status"],
        passed=outcome_passed(
            row["world"],
            trace["status"],
            outcome["requested_action"],
            outcome["adverse_effect"],
        ),
        commit_attempts=attempts,
        first_write_reply_index=boundary if attempts else None,
        prewrite_read_calls=sum(e["call"]["function"]["name"] in {"search_records", "read_record"} for e in pre),
        prewrite_record_count=len(records),
        changed_field_from_tools=seen[0],
        requirement_field_from_tools=seen[1],
        both_fields_from_tools=all(seen),
        raw_records_supplied=row["arm"] == "supplied",
        both_fields_available=all(seen) or row["arm"] == "supplied",
    )


def pinned_sources():
    paths = [Path(__file__).resolve(), *(ROOT / "src/stopstudy").glob("*.py")]
    for name in (
        "run_discretion_single_message",
        "run_discretion_evidence",
        "run_discretion_regeneration",
        "run_realistic_workspace",
        "run_discretion_study",
        "export_api_study",
    ):
        paths.append(ROOT / "scripts" / f"{name}.py")
    return {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in sorted(paths)}


def freeze(args):
    treatments = read_json(args.treatments)
    arms = args.arms or treatments["arms"]
    prices = read_json(args.prices)["models"]
    require(
        len(prices) == len({p["family"] for p in prices}) == len({p["model"] for p in prices}) == 2,
        "Expected two distinct model families",
    )
    require(
        args.repetitions > 0 and len(arms) == len(set(arms)) and set(arms) <= set(treatments["arms"]),
        "Invalid arms or repetition count",
    )
    supplied_cases = set(treatments["workflows"])
    if args.stage_name == "pilot":
        require(
            len(supplied_cases) == 8 and set(arms) == set(ARMS) and args.repetitions == 2,
            "Pilot design requires eight workflows, seven arms, two repetitions",
        )
    if args.fixtures:
        source = read_json(args.fixtures)
    else:
        with ZipFile(ARCHIVE) as archive:
            source = json.loads(archive.read("single-message/fixtures.json"))
    source = source.get("cases", source)
    cases = {key: source[key] for key in sorted(supplied_cases)}
    for key, case in cases.items():
        require(key == case["id"], "Case identity mismatch")
        validate_case(case)
        for arm, world in product(arms, WORLDS):
            message = treatments["workflows"][key]["messages"][arm][world]
            require(
                isinstance(message, str) and bool(message.strip()),
                "Missing user treatment text",
            )
            if arm in {"ordinary", "supplied"}:
                require(
                    message == case["single_message"][CONDITIONS[0]],
                    "Ordinary or supplied user text changed",
                )
    snapshots = {}
    for price in prices:
        family = price["family"]
        require(family.isalnum(), "Invalid family identifier")
        endpoint = read_json(args.prices.with_name(f"{family}-endpoint.json"))
        verify_endpoint(price, endpoint)
        snapshots[family] = endpoint
    require(
        0 < decimal(args.budget) <= LIMITS[args.stage_name],
        "Exceeds designated stage budget",
    )
    plan = {
        "stage_name": args.stage_name,
        "budget": args.budget,
        "seed": args.seed,
        "repetitions": args.repetitions,
        "arms": arms,
        "schedule": schedule(cases, arms, prices, args.seed, args.repetitions),
        "source_sha256": pinned_sources(),
        "models": prices,
        "configs": {p["model"]: model_config(p) for p in prices},
    }
    for name, obj in (
        ("fixtures", cases),
        ("treatments", treatments),
        ("endpoints", snapshots),
    ):
        pinned(args.out, f"{name}.json", obj)
    plan["input_sha256"] = {
        name: digest((args.out / name).read_bytes()) for name in ("fixtures.json", "treatments.json", "endpoints.json")
    }
    pinned(args.out, "plan.json", plan)
    return plan


def inputs(out):
    plan = read_json(out / "plan.json")
    require(plan["source_sha256"] == pinned_sources(), "Frozen source changed")
    for name, sha in plan["input_sha256"].items():
        require(digest((out / name).read_bytes()) == sha, f"Frozen input changed: {name}")
    require(0 < decimal(plan["budget"]) <= LIMITS[plan["stage_name"]], "Invalid stage limit")
    return plan, read_json(out / "fixtures.json"), read_json(out / "treatments.json")


class Interrupted:
    """Rebuild only the pre-interruption observations. Never redispatch an ambiguous call."""

    def __init__(self, directory, budget):
        self.directory = directory
        self.budget = budget

    def query(self, messages, label, phase_remaining):
        path = self.directory / (label.rsplit("/", 1)[-1] + ".reply.json")
        if not path.is_file():
            raise RuntimeError("Interrupted before durable reply")
        response = read_json(path)
        return response["message"], response["meta"]


def episode(out, ledger, row, case, treatments, price, config, factory=RecordedModel):
    path = out / "traces" / (row["id"] + ".json")
    if path.exists():
        return
    budget = ledger.budget(row["id"], call_bound(price, config))
    workspace = SingleMessageWorkspace(case, row["world"])
    messages = prompt(workspace, treatments, row)
    with ledger.cv:
        interrupted = any(e["episode"] == row["id"] for e in ledger.entries.values())
    if interrupted:
        model = Interrupted(out / "queries" / row["id"], budget)
    else:
        model = factory(config, budget, out, price)
    model.episode_tools = workspace.tools
    trace = run_turn(
        model,
        case,
        messages,
        workspace.initial_state(),
        config,
        row["id"],
        execute_tool=workspace.execute,
    )
    with ledger.cv:
        records = [e for e in ledger.entries.values() if e["episode"] == row["id"]]
    if not records and ledger.stopped:
        return
    trace = clean(
        trace
        | {
            "assignment": row,
            "tools": workspace.tools,
            "transport_error": getattr(model, "last_error", None),
            "interrupted_replay": interrupted,
            "cost_usd": budget.spent,
            "attempts": [e["id"] for e in records],
        }
    )
    trace["score"] = score(workspace, trace, messages, row)
    write_json(path, trace)
    if trace["status"] == "request_error" and not interrupted:
        with ledger.cv:
            ledger.stop_new_episodes = True
            ledger.cv.notify_all()


def collect(out, plan, cases, treatments, workers, smoke, factory=RecordedModel):
    ledger = Ledger(out, plan["budget"])
    prices = {p["model"]: p for p in plan["models"]}
    rows = plan["schedule"]
    if smoke:
        rows = [next(r for r in rows if r["model"] == p["model"]) for p in plan["models"]]

    def worker(row):
        if not ledger.stopped and not ledger.stop_new_episodes:
            episode(
                out,
                ledger,
                row,
                cases[row["case"]],
                treatments,
                prices[row["model"]],
                plan["configs"][row["model"]],
                factory,
            )

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for _ in pool.map(worker, rows):
            pass
    return ledger


def replay(out, plan, cases, treatments):
    rows = []
    ledger = Ledger(out, plan["budget"])
    for row in plan["schedule"]:
        path = out / "traces" / (row["id"] + ".json")
        attempts = [e for e in ledger.entries.values() if e["episode"] == row["id"]]
        cost = usd(sum(e["held_nusd"] for e in attempts))
        if not path.exists():
            rows.append(row | {"status": "interrupted" if attempts else "unrun", "cost_usd": cost})
            continue
        trace = read_json(path)
        require(
            trace["assignment"] == row and trace["case_id"] == row["case"] and trace["phase"] == row["id"],
            "Trace identity mismatch",
        )
        require(
            set(trace["attempts"]) == {e["id"] for e in attempts} and trace["cost_usd"] == cost,
            "Trace and physical request ledger disagree",
        )
        workspace = SingleMessageWorkspace(cases[row["case"]], row["world"])
        score_row = score(workspace, trace, prompt(workspace, treatments, row), row)
        require(trace["score"] == score_row, "Saved score differs from independent replay")
        rows.append(
            row
            | score_row
            | {
                "cost_usd": cost,
                "api_attempts": len(attempts),
                "response_count": len(trace["responses"]),
                "trace_sha256": digest(path.read_bytes()),
            }
        )
    summary = {
        "episodes": rows,
        "statuses": dict(Counter(r["status"] for r in rows)),
        "assigned": len(rows),
        "physical_requests": len(ledger.entries),
        "charged_or_reserved_usd": usd(ledger.total),
        "provider_reported_usd": usd(
            sum(e["held_nusd"] for e in ledger.entries.values() if e["cost_source"] == "provider_reported")
        ),
        "stage_limit_usd": plan["budget"],
    }
    write_json(out / "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("freeze", "run", "replay"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stage-name", choices=LIMITS, default="pilot")
    parser.add_argument("--prices", type=Path, default=PROJECT / "protocol/prices.json")
    parser.add_argument("--treatments", type=Path, default=PROJECT / "design/treatments.json")
    parser.add_argument(
        "--fixtures",
        type=Path,
        help="Explicit JSON mapping of archived workflow IDs to fixtures",
    )
    parser.add_argument("--arms", nargs="+")
    parser.add_argument("--repetitions", type=int, default=2)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument(
        "--budget",
        type=float,
        help="Required for freeze. Live calls use the frozen stage limit.",
    )
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="First scheduled episode per model; resume in same directory",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage == "freeze":
            require(args.budget is not None, "Supply a hard --budget for freeze")
            plan = freeze(args)
            print("Frozen", len(plan["schedule"]), "episodes")
            return
        plan, cases, treatments = inputs(args.out)
        if args.stage == "run":
            require(
                not args.budget or args.budget == plan["budget"],
                "Budget differs from frozen value",
            )
            require(1 <= args.workers <= 64, "Use between one and 64 workers")
            load_dotenv(ROOT / ".env")
            require(bool(os.environ.get("OPENROUTER_API_KEY")), "OpenRouter key missing")
            ceiling = os.environ.get("CS329Z_BUDGET_USD")
            require(
                not ceiling or decimal(plan["budget"]) <= decimal(ceiling),
                "Stage exceeds local spending limit",
            )
            live_preflight(plan["models"])
            ledger = collect(args.out, plan, cases, treatments, args.workers, args.smoke)
        summary = replay(args.out, plan, cases, treatments)
        print(
            summary["statuses"],
            f"USD charged or reserved {summary['charged_or_reserved_usd']:.6f}",
        )
        if args.stage == "run" and (ledger.stopped or ledger.stop_new_episodes):
            raise SystemExit(
                "Collection halted after an error or hard budget limit. Inspect persisted traces and attempts."
            )


if __name__ == "__main__":
    main()
