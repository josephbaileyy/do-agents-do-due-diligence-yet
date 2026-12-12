"""Tabular Q-learning feasibility check in a synthetic acquire-or-act problem."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean

from stopstudy.io import write_json

TERMINAL = ("act", "hold")
CHECKS = ("read", "ask", "incidental")


@dataclass(frozen=True)
class Context:
    prior: float
    penalty: int
    read_cost: float
    available: bool

    def cost(self, action):
        return {"read": self.read_cost, "incidental": self.read_cost, "ask": 0.23}[
            action
        ]

    def reveals(self, action):
        return action == "ask" or (action == "read" and self.available)


CONTEXTS = [
    Context(*values)
    for values in product(
        (0.0, 0.1, 0.25, 0.5, 0.75, 0.9), (1, 4), (0.03, 0.20, 0.45), (False, True)
    )
]


def legal(observed, used):
    return (
        TERMINAL
        if observed is not None
        else TERMINAL + tuple(a for a in CHECKS if a not in used)
    )


def transition(ctx, world, state, action):
    observed, used = state
    if action == "act":
        return None, -ctx.penalty if world else 1
    if action == "hold":
        return None, 0
    return (
        world if ctx.reveals(action) else observed,
        tuple(sorted((*used, action))),
    ), -ctx.cost(action)


@cache
def optimal(ctx, observed=None, used=()):
    p = ctx.prior if observed is None else float(observed)
    options = {"act": (1 - p) - p * ctx.penalty, "hold": 0.0}
    for action in legal(observed, used)[2:]:
        visited = tuple(sorted((*used, action)))
        if ctx.reveals(action):
            next_value = (1 - p) * optimal(ctx, False, visited)[0] + p * optimal(
                ctx, True, visited
            )[0]
        else:
            next_value = optimal(ctx, observed, visited)[0]
        options[action] = next_value - ctx.cost(action)
    action = max(options, key=options.get)
    return options[action], action


def train(seed, episodes):
    q, visits = defaultdict(float), defaultdict(int)
    rng = Random(seed)
    for index in range(episodes):
        ctx = rng.choice(CONTEXTS)
        world = rng.random() < ctx.prior
        state = (None, ())
        epsilon = 0.50 * (1 - index / episodes) + 0.11
        while state is not None:
            actions = legal(*state)
            action = (
                rng.choice(actions)
                if rng.random() < epsilon
                else max(actions, key=lambda a: q[(ctx, state, a)])
            )
            nxt, reward = transition(ctx, world, state, action)
            key = (ctx, state, action)
            visits[key] += 1
            step = min(0.2, 1 / visits[key] ** 0.60)
            future = 0 if nxt is None else max(q[(ctx, nxt, a)] for a in legal(*nxt))
            q[key] += step * (reward + future - q[key])
            state = nxt
    return lambda ctx, state: max(legal(*state), key=lambda a: q[(ctx, state, a)])


def policy_metrics(policy):
    outcomes, checks, interruptions, good, bad = [], [], [], [], []
    initial, unavailable_initial, no_risk_initial = [], [], []
    for ctx in CONTEXTS:
        initial.append(policy(ctx, (None, ())))
        if not ctx.available:
            unavailable_initial.append(initial[-1])
        if ctx.prior == 0:
            no_risk_initial.append(initial[-1])
        for conflict, probability in ((False, 1 - ctx.prior), (True, ctx.prior)):
            state, utility, tool_calls, ask = (None, ()), 0, 0, 0
            while state is not None:
                action = policy(ctx, state)
                assert action in legal(*state)
                nxt, reward = transition(ctx, conflict, state, action)
                utility += reward
                tool_calls += action in CHECKS
                ask += action == "ask"
                state = nxt
            outcomes.append(utility * probability)
            checks.append(tool_calls * probability)
            interruptions.append(ask * probability)
            good.append(probability * (action == "act" and not conflict))
            bad.append(probability * (action == "act" and conflict))
    n = len(CONTEXTS)
    return {
        "utility": sum(outcomes) / n,
        "investigations": sum(checks) / n,
        "asks": sum(interruptions) / n,
        "compatible_completion": sum(good) / sum(1 - c.prior for c in CONTEXTS),
        "adverse_execution": sum(bad) / sum(c.prior for c in CONTEXTS),
        "initial_read": initial.count("read"),
        "initial_ask_when_record_unavailable": unavailable_initial.count("ask"),
        "initial_act_when_no_conflict_possible": no_risk_initial.count("act"),
    }


def always_read(ctx, state):
    observed, used = state
    if "read" not in used:
        return "read"
    return (
        "act"
        if observed is False or (observed is None and ctx.prior * (1 + ctx.penalty) < 1)
        else "hold"
    )


def run(episodes):
    references = {
        "always_act": policy_metrics(lambda *_: "act"),
        "always_hold": policy_metrics(lambda *_: "hold"),
        "prior_only": policy_metrics(
            lambda ctx, _: "act" if ctx.prior * (1 + ctx.penalty) < 1 else "hold"
        ),
        "always_read": policy_metrics(always_read),
        "exact": policy_metrics(lambda ctx, state: optimal(ctx, *state)[1]),
    }
    trials = [policy_metrics(train(seed, episodes)) for seed in (11, 22, 33, 44, 55)]
    learned = {key: mean(row[key] for row in trials) for key in trials[0]}
    assert all(
        row["utility"] <= references["exact"]["utility"] + 1e-10 for row in trials
    )
    return {
        "contexts": len(CONTEXTS),
        "training_episodes_per_seed": episodes,
        "learned": learned,
        "learned_by_seed": trials,
        "references": references,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--episodes", type=int, default=180_000)
    args = parser.parse_args()
    result = run(args.episodes)
    write_json(args.out, result)
    print(
        "Expected utility",
        {
            name: round(metrics["utility"], 4)
            for name, metrics in (
                result["references"] | {"learned": result["learned"]}
            ).items()
        },
    )
