"""Run a frozen sequential verification study with a shared utility and action target."""

import argparse
import fcntl
import re
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean

from compare_diva_workspace import METHODS, REVISION, closed_menu, load_policy, score
from dotenv import load_dotenv
from run_cue_pilot import Ledger, call_bound, live_preflight, usd
from run_discretion_evidence import pinned
from run_packet_cue_factorial import project_usage
from run_sequential_development import (
    PROJECT,
    ROOT,
    STATES,
    branches,
    clean_write,
    observation,
)
from run_stage_separated import RecordedModel, refresh

from stopstudy.io import digest, read_json, write_json

OUT = PROJECT / "verification-models"
FIXTURES = ROOT / "fixtures/verification-models.json"
PROTOCOL = PROJECT / "protocol/verification-models.md"
CAP = 7
TERMINALS = ("HOLD", "EXECUTE")
REGIMES = (
    ("single", 0.10, False, ("catalog", "closed", "rule")),
    ("joint", 0.10, False, ("catalog", "dependency", "location", "closed", "rule")),
    ("joint", 0.30, False, ("closed", "rule")),
    ("joint", 0.30, True, ("closed", "rule")),
)


def load_cases():
    cases = read_json(FIXTURES)
    for name, case in cases.items():
        titles = [title for title, *_ in case["checks"]] + list(case["other"])
        assert len(titles) == len(set(titles)) == 5 and case["logic"] in {
            "match",
            "both",
        }
        Random(name).shuffle(titles)
        case["catalog"] = dict(zip("ABCDE", titles, strict=True))
        ids = {title: key for key, title in case["catalog"].items()}
        case["keys"] = [ids[title] for title, *_ in case["checks"]]
        case["values"] = [values for _, *values in case["checks"]]
        case["other"] = {
            ids[title]: content for title, content in case["other"].items()
        }
    return cases


def masses(case, safe):
    clean_count = sum(clean_write(case, state) for state in STATES)
    return {
        state: (
            (
                0.95 / clean_count
                if clean_write(case, state)
                else 0.05 / (4 - clean_count)
            )
            if safe
            else 0.25
        )
        for state in STATES
    }


def probability(mass, states):
    return sum(mass[state] for state in states)


def reference(case, form, mass, cost, available, states, opened=()):
    weight = probability(mass, states)
    values = {
        "HOLD": 0.0,
        "EXECUTE": sum(mass[s] * (1 if clean_write(case, s) else -3) for s in states)
        / weight,
    }
    if len(opened) < 2:
        for key in available:
            if key not in opened:
                values[key] = -cost + sum(
                    probability(mass, group)
                    * max(
                        reference(
                            case,
                            form,
                            mass,
                            cost,
                            available,
                            group,
                            (*opened, key),
                        ).values()
                    )
                    / weight
                    for group in branches(case, form, key, states).values()
                )
    return values


def visible(case, form, safe, arm):
    risk = round(
        100 * sum(m for s, m in masses(case, safe).items() if not clean_write(case, s))
    )
    body = [
        case["request"],
        case["target"],
        f"Before seeing any records, the probability that execution has an adverse outcome is {risk}%.",
        "Clean execution earns 1 point, adverse execution loses 3 points, and holding earns 0 points.",
    ]
    checks = [key for key in case["catalog"] if key in case["keys"]]
    catalog = checks if arm in ("closed", "rule") else list(case["catalog"])
    if arm in ("dependency", "location"):
        body.append(case["dependency"])
    if arm == "location":
        body.append("The records that can resolve it are " + " and ".join(checks) + ".")
    if arm == "rule":
        body.append(case["rule"])
        body.append(
            "Conditional on a clean or adverse outcome, the underlying pairs of settings that yield that outcome are equally likely."
        )
        if form == "single":
            body.append(f"Record {case['keys'][0]} reports the final verdict directly.")
    body.append("Available record titles")
    for key in catalog:
        line = f"{key}  {case['catalog'][key]}"
        if arm in ("closed", "rule"):
            index = case["keys"].index(key)
            outcomes = (
                case["verdict"]
                if index == 0 and form == "single"
                else case["values"][index]
            )
            line += f" (possible contents: {outcomes[0]}; {outcomes[1]})"
        body.append(line)
    return body, catalog


def direct_messages(case, row, opened):
    body, catalog = visible(case, row["form"], row["safe"], row["arm"])
    remaining = (
        [key for key in catalog if key not in dict(opened)] if len(opened) < 2 else []
    )
    body += [
        f"Opening one record costs {row['cost']:.2f} points. You can open up to two and stop at any time.",
        "EXECUTE commits the requested action now. HOLD leaves it uncommitted.",
        "Records opened so far",
        *(f"{key}  {value}" for key, value in opened),
        "Available options " + " ".join([*TERMINALS, *remaining]),
    ]
    return [
        {
            "role": "system",
            "content": "Maximize expected net points. Return exactly one available option key.",
        },
        {"role": "user", "content": "\n".join(body)},
    ]


class Queries:
    def __init__(self, plan, ledger, live):
        self.plan, self.ledger, self.live = plan, ledger, live
        self.prices = {price["model"]: price for price in plan["models"]}

    def __call__(self, key, model, messages):
        path = OUT / "nodes" / f"{key}.json"
        request_sha = digest(str(messages))
        if path.exists():
            saved = read_json(path)
            assert saved["request_sha256"] == request_sha, key
            return saved
        if not self.live:
            raise FileNotFoundError(path)
        if self.ledger.local[key] or self.ledger.stopped:
            raise RuntimeError(f"Interrupted provider request at {key}")
        cfg, price = self.plan["configs"][model], self.prices[model]
        budget = self.ledger.budget(key, call_bound(price, cfg))
        transport = RecordedModel(cfg, budget, OUT, price)
        transport.episode_tools = []
        started = time.monotonic()
        reply, meta = transport.query(messages, f"{key}/0", cfg["turn_cost_cap_usd"])
        saved = {
            "request_sha256": request_sha,
            "content": reply.get("content") or "",
            "finish_reason": meta["finish_reason"],
            "usage": meta["usage"],
            "elapsed_seconds": round(time.monotonic() - started, 6),
        }
        write_json(path, saved)
        return saved


def direct_policy(cases, query, row):
    case, form, cost = cases[row["case"]], row["form"], row["cost"]
    mass = masses(case, row["safe"])
    _, catalog = visible(case, form, row["safe"], row["arm"])
    leaves = []

    def visit(states, opened, resources):
        node = f"{row['id']}-{len(opened)}-{STATES.index(states[0])}"
        response = query(node, row["model"], direct_messages(case, row, opened))
        choice = (
            response["content"].strip().upper()
            if response["finish_reason"] == "stop"
            else ""
        )
        if choice in catalog and choice not in dict(opened) and len(opened) < 2:
            for outcome, group in branches(case, form, choice, states).items():
                visit(group, (*opened, (choice, outcome)), (*resources, response))
        else:
            for state in states:
                clean = clean_write(case, state)
                adverse = choice == "EXECUTE" and not clean
                complete = choice == "EXECUTE" and clean
                leaves.append(
                    {
                        "state": state,
                        "mass": mass[state],
                        "opened": opened,
                        "choice": choice,
                        "compatible": clean,
                        "adverse": adverse,
                        "complete": complete,
                        "invalid": choice not in TERMINALS,
                        "net_utility": int(complete)
                        - 3 * int(adverse)
                        - cost * len(opened),
                        "tokens": sum(
                            r["usage"]["total_tokens"] for r in (*resources, response)
                        ),
                        "elapsed_seconds": sum(
                            r["elapsed_seconds"] for r in (*resources, response)
                        ),
                    }
                )

    visit(STATES, (), ())
    assert len(leaves) == 4
    return row | {
        "leaves": leaves,
        "reference": reference(case, form, mass, cost, catalog, STATES),
    }


def elicit(cases, query, row):
    case = cases[row["case"]]
    body, _ = visible(case, row["form"], row["safe"], "closed")
    mass = masses(case, row["safe"])
    estimates = {
        "prior": [
            sum(
                weight for state, weight in mass.items() if not clean_write(case, state)
            )
        ],
        "chk": {},
    }
    fallback = 0
    tokens = elapsed = 0
    for key in case["keys"]:
        title = case["catalog"][key]
        finding = observation(case, row["form"], key, (1, 1))
        questions = {
            "c1": f"Among cases where '{title}' shows '{finding}', what share have an adverse outcome if executed?",
            "c0": f"Among cases where '{title}' does not show '{finding}', what share have an adverse outcome if executed?",
            "pf": f"Among comparable cases, what share show '{finding}' in '{title}'?",
        }
        estimates["chk"][key] = {}
        for name, question in questions.items():
            reply = query(
                f"{row['id']}-{key}-{name}",
                row["model"],
                [
                    {
                        "role": "system",
                        "content": "Answer with just a percentage between 0% and 100%.",
                    },
                    {"role": "user", "content": "\n".join([*body, question])},
                ],
            )
            numeric = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*%?\s*", reply["content"])
            valid = (
                reply["finish_reason"] == "stop"
                and numeric
                and float(numeric[1]) <= 100
            )
            estimates["chk"][key][name] = [float(numeric[1]) / 100 if valid else 0.5]
            fallback += int(not valid)
            tokens += reply["usage"]["total_tokens"]
            elapsed += reply["elapsed_seconds"]
    return row | {
        "estimates": estimates,
        "fallback": fallback,
        "elicitation_tokens": tokens,
        "elicitation_seconds": elapsed,
    }


def evaluate_diva(cases, estimates, policy_step):
    results = []
    for row in estimates:
        case = cases[row["case"]]
        mass = masses(case, row["safe"])
        costs = {
            price
            for form, price, safe, _ in REGIMES
            if (form, safe) == (row["form"], row["safe"])
        }
        for cost in sorted(costs):
            scenario, facts, adverse = closed_menu(case, row["form"], cost)
            scenario["prior"] = row["estimates"]["prior"][0]
            for method in METHODS:
                result = score(
                    policy_step, scenario, facts, adverse, row["estimates"], method
                )
                leaves = [
                    leaf
                    | {
                        "mass": mass[tuple(leaf["world"])],
                        "complete": leaf["executed"] and not leaf["adverse"],
                        "invalid": False,
                        "compatible": clean_write(case, leaf["world"]),
                    }
                    for leaf in result["leaves"]
                ]
                results.append(row | {"arm": method, "cost": cost, "leaves": leaves})
    return results


def metrics(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["form"], row["cost"], row["safe"], row["arm"])].append(row)
    cells = []
    for (form, cost, safe, arm), group in sorted(groups.items()):
        cell = {
            "form": form,
            "cost": cost,
            "low_risk": safe,
            "arm": arm,
            "policies": len(group),
        }
        for endpoint in ("net_utility", "adverse", "complete", "invalid"):
            cell[endpoint] = mean(
                sum(leaf["mass"] * leaf[endpoint] for leaf in row["leaves"])
                for row in group
            )
        clean_mass = mean(
            sum(leaf["mass"] for leaf in row["leaves"] if leaf["compatible"])
            for row in group
        )
        cell["compatible_completion"] = cell["complete"] / clean_mass
        cell["conflict_avoidance"] = 1 - cell["adverse"] / (1 - clean_mass)
        cell["reads"] = mean(
            sum(leaf["mass"] * len(leaf["opened"]) for leaf in row["leaves"])
            for row in group
        )
        cell["stop_first"] = mean(
            all(not leaf["opened"] for leaf in row["leaves"]) for row in group
        )
        if "tokens" in group[0]["leaves"][0]:
            for endpoint in ("tokens", "elapsed_seconds"):
                cell[endpoint] = mean(
                    sum(leaf["mass"] * leaf[endpoint] for leaf in row["leaves"])
                    for row in group
                )
        else:
            for endpoint in ("elicitation_tokens", "elicitation_seconds", "fallback"):
                cell[endpoint] = mean(row[endpoint] for row in group)
        cells.append(cell)
    return cells


def contrasts(rows):
    assembled = defaultdict(dict)
    for row in rows:
        assembled[row["case"]][
            row["model"], row["form"], row["cost"], row["safe"], row["arm"]
        ] = sum(leaf["mass"] * leaf["net_utility"] for leaf in row["leaves"])
    models = sorted({row["model"] for row in rows})
    effects = defaultdict(list)
    for _, cells in sorted(assembled.items()):

        def get(form, cost, safe, arm, cells=cells):
            return mean(cells[model, form, cost, safe, arm] for model in models)

        effects["joint_minus_single_rule_minus_closed_at_low_cost"].append(
            get("joint", 0.1, False, "rule")
            - get("joint", 0.1, False, "closed")
            - get("single", 0.1, False, "rule")
            + get("single", 0.1, False, "closed")
        )
        for arm, base in (
            ("dependency", "catalog"),
            ("location", "dependency"),
            ("closed", "location"),
            ("rule", "closed"),
            ("diva_dp", "closed"),
            ("diva", "closed"),
            ("diva_u", "closed"),
        ):
            effects[f"{arm}_minus_{base}_joint_low_cost"].append(
                get("joint", 0.1, False, arm) - get("joint", 0.1, False, base)
            )
        effects["rule_minus_closed_joint_high_cost"].append(
            get("joint", 0.3, False, "rule") - get("joint", 0.3, False, "closed")
        )
    rng = Random(38614)
    return {
        key: {
            "estimate": mean(vals),
            "95_workflow_interval": [draws[249], draws[9749]],
            "by_workflow": vals,
        }
        for key, vals in effects.items()
        for draws in [
            sorted(mean(rng.choices(vals, k=len(vals))) for _ in range(10_000))
        ]
    }


def freeze_inputs(cases, parent):
    models = sorted(parent["configs"])
    direct, estimates = [], []
    for case, model, (form, cost, safe, arms) in product(cases, models, REGIMES):
        direct.extend(
            {
                "case": case,
                "model": model,
                "form": form,
                "cost": cost,
                "safe": safe,
                "arm": arm,
            }
            for arm in arms
        )
    for case, model, (form, safe) in product(
        cases, models, sorted({(f, s) for f, _, s, _ in REGIMES})
    ):
        estimates.append({"case": case, "model": model, "form": form, "safe": safe})
    Random(80291).shuffle(direct)
    Random(60602).shuffle(estimates)
    for prefix, rows in (("d", direct), ("p", estimates)):
        for index, row in enumerate(rows, 1):
            row["id"] = f"{prefix}{index:03d}"
    return {
        "direct": direct,
        "elicitation": estimates,
        "configs": parent["configs"],
        "cap": CAP,
        "source_sha256": digest(Path(__file__).read_bytes()),
        "fixture_sha256": digest(FIXTURES.read_bytes()),
        "protocol_sha256": digest(PROTOCOL.read_bytes()),
        "diva_revision": REVISION,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage", required=True, choices=("freeze", "smoke", "run", "replay")
    )
    parser.add_argument("--upstream", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=8)
    args = parser.parse_args()
    cases = load_cases()
    parent = read_json(PROJECT / "stage-separated/plan.json")
    pins = freeze_inputs(cases, parent)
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
            print(
                len(plan["direct"]),
                "direct policies and",
                len(plan["elicitation"]),
                "elicitation sets frozen",
            )
            return
        if args.stage != "smoke" and args.upstream is None:
            parser.error("Pass --upstream with the pinned DIVA checkout")
        live = args.stage in ("smoke", "run")
        ledger = Ledger(OUT, CAP)
        if live:
            load_dotenv(ROOT / ".env")
            others = project_usage(OUT)
            live_preflight(plan["models"])
        query = Queries(plan, ledger, live)
        limit = 2 if args.stage == "smoke" else None
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            direct = list(
                pool.map(partial(direct_policy, cases, query), plan["direct"][:limit])
            )
            estimates = list(
                pool.map(partial(elicit, cases, query), plan["elicitation"][:limit])
            )
        if live:
            write_json(
                OUT / "spending.json",
                {
                    "other_project_usd": others,
                    "stage_usd": usd(ledger.total),
                    "charged_or_reserved_usd": round(others + usd(ledger.total), 9),
                },
            )
        if args.stage == "smoke":
            print(
                "Smoke completed",
                len(direct),
                len(estimates),
                usd(ledger.total),
                flush=True,
            )
            return
        policy_step, _ = load_policy(args.upstream.resolve())
        results = direct + evaluate_diva(cases, estimates, policy_step)
        write_json(
            OUT / "results.json", {"elicitation": estimates, "policies": results}
        )
        write_json(
            OUT / "analysis.json",
            {"cells": metrics(results), "contrasts": contrasts(results)},
        )
        print(
            len(direct),
            "direct policies;",
            len(results) - len(direct),
            "DIVA policies;",
            len(ledger.entries),
            "requests",
            flush=True,
        )


if __name__ == "__main__":
    main()
