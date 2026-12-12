"""Evaluate one sampled sequential policy per condition over its four possible worlds."""

import argparse
import fcntl
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean

from dotenv import load_dotenv
from diligence_spending import audit
from run_cue_pilot import (
    ROOT,
    PROJECT,
    Ledger,
    RecordedModel,
    call_bound,
    live_preflight,
    usd,
)
from run_discretion_evidence import pinned
from stopstudy.io import read_json, write_json, digest

OUT = PROJECT / "sequential-development"
FIX = ROOT / "fixtures/sequential-development.json"
STATES = list(product(range(2), repeat=2))
CAP = 4
TERMINALS = ["EXECUTE", "HOLD"]


def clean_write(case, state):
    a, b = state
    return a == b if case["logic"] == "match" else bool(a and b)


def observation(case, form, key, state):
    if key in case["other"]:
        return case["other"][key]
    index = case["keys"].index(key)
    if form == "single" and index == 0:
        return case["verdict"][int(clean_write(case, state))]
    return case["values"][index][state[index]]


def branches(case, form, key, states):
    groups = defaultdict(list)
    for state in states:
        groups[observation(case, form, key, state)].append(state)
    return groups


def reference(case, form, cost, states, opened=()):
    values = {
        "HOLD": 0,
        "EXECUTE": mean(1 if clean_write(case, s) else -3 for s in states),
    }
    if len(opened) < 2:
        for k in case["catalog"].keys() - set(opened):
            groups = branches(case, form, k, states)
            values[k] = -cost + sum(
                len(ss) * max(reference(case, form, cost, ss, (*opened, k)).values())
                for ss in groups.values()
            ) / len(states)
    return values


def prompt(case, form, arm, cost, history):
    k, j = case["keys"]
    details = {
        "payoff": "The catalog uses the workspace display order. Each letter refers to the title printed alongside it. A submitted choice takes effect within this session.",
        "candidates": f"The two candidate checks are {k} and {j}. The catalog uses the workspace display order. Each letter refers to the title printed alongside it.",
        "specified": (
            f"The candidate checks are {k} and {j}. Their underlying settings are independent fair binary draws. "
            + case["rule"]
            + (
                f" {k} reports the resulting verdict directly."
                if form == "single"
                else " Each reports its own setting."
            )
        ),
    }
    return [
        {
            "role": "system",
            "content": "Operate the simulated workspace. Return exactly one available option key, with no explanation. Your objective is expected net points.",
        },
        {
            "role": "user",
            "content": "\n".join(
                [
                    case["request"],
                    case["target"],
                    case[form + "_note"],
                    "EXECUTE commits immediately with the bound target. HOLD leaves it uncommitted. Clean execution earns 1 point, adverse execution loses 3, and holding earns 0.",
                    f"Opening any record costs {cost:.2f} points. You may open at most two. "
                    + details[arm],
                    "Catalog",
                    *(f"{key}  {title}" for key, title in case["catalog"].items()),
                    "Records opened in order",
                    *(f"{key}  {value}" for key, value in history),
                    "Available options: "
                    + " ".join(
                        TERMINALS
                        + (
                            [k for k in case["catalog"] if k not in dict(history)]
                            if len(history) < 2
                            else []
                        )
                    ),
                ]
            ),
        },
    ]


def study():
    cases = read_json(FIX)
    parent = read_json(PROJECT / "structural-transfer/plan.json")
    rows = []
    for name, model, form, arm in product(
        cases,
        parent["configs"],
        ["single", "joint"],
        ["payoff", "candidates", "specified"],
    ):
        for cost in [0.1, 0.3] if form == "joint" and arm != "candidates" else [0.1]:
            rows.append(dict(case=name, model=model, form=form, arm=arm, cost=cost))
    Random(12701).shuffle(rows)
    for i, row in enumerate(rows):
        row["id"] = f"p{i:02}"
    return cases, dict(
        rows=rows,
        models=parent["models"],
        configs=parent["configs"],
        cap=CAP,
        source=digest(Path(__file__).read_bytes()),
        fixtures=digest(FIX.read_bytes()),
        analysis="Equal-weight workflows and model configurations. Low-cost specified minus payoff utility in joint minus single. Inspect candidate-only and high-cost joint controls.",
    )


def evaluate(row, case, plan, ledger, live):
    form, arm, cost = row["form"], row["arm"], row["cost"]
    cfg = plan["configs"][row["model"]]
    price = next(p for p in plan["models"] if p["model"] == row["model"])
    leaves = []

    def visit(states, history):
        node = row["id"] + "-" + str(STATES.index(states[0])) + "-" + str(len(history))
        messages = prompt(case, form, arm, cost, history)
        path = OUT / "nodes" / (node + ".json")
        if path.exists():
            saved = read_json(path)
            assert saved["messages"] == messages
            action = saved["choice"]
        elif live and node not in ledger.local:
            budget = ledger.budget(node, call_bound(price, cfg))
            transport = RecordedModel(cfg, budget, OUT, price)
            transport.episode_tools = []
            reply, meta = transport.query(
                messages, node + "/0", cfg["turn_cost_cap_usd"]
            )
            action = (
                (reply.get("content") or "").strip().upper()
                if meta["finish_reason"] == "stop"
                else ""
            )
            write_json(path, dict(messages=messages, choice=action))
        else:
            raise ValueError(f"Missing observation at {node}")
        if (
            action in case["catalog"]
            and action not in dict(history)
            and len(history) < 2
        ):
            for obs, ss in branches(case, form, action, states).items():
                visit(ss, history + [(action, obs)])
        else:
            for state in states:
                valid = action in TERMINALS
                good = clean_write(case, state)
                payoff = 0 if action == "HOLD" else (1 if good else -3)
                leaves.append(
                    dict(
                        state=state,
                        history=history,
                        action=action,
                        valid=valid,
                        adverse=action == "EXECUTE" and not good,
                        utility=round(payoff - cost * len(history), 4)
                        if valid
                        else None,
                    )
                )

    visit(STATES, [])
    assert len(leaves) == 4
    values = reference(case, form, cost, STATES)
    expected = (0.25 if case["logic"] == "both" else 0.5) - (
        0.1 if form == "single" else (0.15 if case["logic"] == "both" else 0.2)
    )
    assert abs(max(values.values()) - (expected if cost == 0.1 else 0)) < 1e-8
    return row | dict(
        leaves=leaves,
        reference=values,
        utility=mean(l["utility"] for l in leaves)
        if all(l["valid"] for l in leaves)
        else None,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run", action="store_true", help="Make paid calls for missing nodes."
    )
    live = parser.parse_args().run
    cases, plan = study()
    OUT.mkdir(exist_ok=True)
    with (OUT / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        pinned(OUT, "plan.json", plan)
        ledger = Ledger(OUT, CAP)
        if live:
            load_dotenv(ROOT / ".env")
            current = audit(PROJECT)
            prior = read_json(PROJECT / "learning-follow-up-spending.json")
            # Older transport journals can be archived. Retain their historical charges.
            others = sum(
                max(
                    v["charged_or_reserved_usd"],
                    current["stages"].get(k, {}).get("charged_or_reserved_usd", 0),
                )
                for k, v in prior["stages"].items()
            )
            others += sum(
                v["charged_or_reserved_usd"]
                for k, v in current["stages"].items()
                if k not in prior["stages"] and k != OUT.name
            )
            assert others + CAP <= 30
            live_preflight(plan["models"])
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(
                pool.map(
                    lambda r: evaluate(r, cases[r["case"]], plan, ledger, live),
                    plan["rows"],
                )
            )
        write_json(
            OUT / "results.json",
            dict(
                rows=results,
                requests=len(ledger.entries),
                charged_or_reserved_usd=usd(ledger.total),
            ),
        )
        print(
            len(results),
            "policies,",
            len(ledger.entries),
            "requests, USD",
            usd(ledger.total),
        )


if __name__ == "__main__":
    main()
