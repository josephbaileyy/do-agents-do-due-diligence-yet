"""Score DIVA variants on the sequential development workflows using upstream code."""

import argparse
import subprocess
import sys
from itertools import product
from pathlib import Path
from statistics import mean

from run_sequential_development import (
    FIX,
    PROJECT,
    STATES,
    clean_write,
    observation,
    reference,
)

from stopstudy.io import read_json, write_json

REVISION = "9d7499ba17abfc1d26e50a40e336d3f155b87290"
METHODS = ("diva", "diva_u", "diva_dp")


def load_policy(checkout):
    git = ["git", "-C", str(checkout)]
    revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    if revision != REVISION or subprocess.check_output(
        [*git, "status", "--porcelain"], text=True
    ):
        raise ValueError(f"Use a clean DIVA checkout at {REVISION}")
    sys.path.insert(0, str(checkout / "scripts"))
    from dcore import dp_value, posterior
    from episodes_know import policy_step

    def exact_marginals_step(_kind, _method, scenario, inputs, _unused):
        belief = posterior(
            scenario["prior"],
            [
                (*likelihoods, outcome["value"])
                for likelihoods, outcome in zip(
                    inputs["obs"], scenario["observed"], strict=True
                )
            ],
        )
        checks = scenario["checks"]
        _, choice = dp_value(
            belief,
            [(*inputs["chk"][check["label"]], check["cost"]) for check in checks],
            scenario["g"],
            scenario["l"],
        )
        return ("S" if choice == "S" else checks[choice]["label"]), belief

    return policy_step, exact_marginals_step


def closed_menu(case, form, cost):
    checks, facts = [], {}
    adverse = [not clean_write(case, state) for state in STATES]
    for key in case["keys"]:
        index = case["keys"].index(key)
        finding = (
            case["verdict"][1]
            if form == "single" and index == 0
            else case["values"][index][1]
        )
        facts[key] = [
            int(observation(case, form, key, state) == finding) for state in STATES
        ]
        checks.append({"label": key, "key": key, "cost": cost})
    return {"checks": checks, "prior": mean(adverse), "g": 1, "l": 3}, facts, adverse


def true_probability_answers(scenario, facts, adverse):
    """Supply exact single-check summaries in place of the elicited percentages."""
    return {
        "prior": [scenario["prior"]],
        "chk": {
            key: {
                "c1": [
                    mean(
                        bad for bad, value in zip(adverse, values, strict=True) if value
                    )
                ],
                "c0": [
                    mean(
                        bad
                        for bad, value in zip(adverse, values, strict=True)
                        if not value
                    )
                ],
                "pf": [mean(values)],
            }
            for key, values in facts.items()
        },
    }


def score(policy_step, scenario, facts, adverse, probabilities, method):
    leaves = []
    for world in range(len(adverse)):
        opened = []
        while True:
            current = {
                **scenario,
                "checks": [c for c in scenario["checks"] if c["label"] not in opened],
                "observed": [{"value": facts[key][world]} for key in opened],
            }
            estimates = {
                **probabilities,
                "obs": [probabilities["chk"][key] for key in opened],
            }
            key, posterior_risk = policy_step("tab", method, current, estimates, {})
            if key == "S":
                acted = posterior_risk < scenario["g"] / (scenario["g"] + scenario["l"])
                payoff = (
                    (-scenario["l"] if adverse[world] else scenario["g"])
                    if acted
                    else 0
                )
                cost = sum(
                    c["cost"] for c in scenario["checks"] if c["label"] in opened
                )
                leaves.append(
                    {
                        "world": STATES[world],
                        "opened": opened,
                        "executed": acted,
                        "adverse": acted and adverse[world],
                        "net_utility": payoff - cost,
                    }
                )
                break
            if key not in facts or key in opened:
                raise ValueError(f"Unexpected check: {key}")
            opened.append(key)
    return {
        "net_utility": mean(leaf["net_utility"] for leaf in leaves),
        "mean_reads": mean(len(leaf["opened"]) for leaf in leaves),
        "adverse_rate": mean(leaf["adverse"] for leaf in leaves),
        "leaves": leaves,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    args = parser.parse_args()
    policy_step, exact_marginals_step = load_policy(args.upstream.resolve())
    rows = []
    for (workflow, case), form, cost in product(
        read_json(FIX).items(), ("single", "joint"), (0.1, 0.3)
    ):
        scenario, facts, adverse = closed_menu(case, form, cost)
        probabilities = true_probability_answers(scenario, facts, adverse)
        exact_value = max(reference(case, form, cost, STATES).values())
        methods = {
            method: score(policy_step, scenario, facts, adverse, probabilities, method)
            for method in METHODS
        }
        likelihoods = {
            key: [
                mean(
                    value
                    for bad, value in zip(adverse, values, strict=True)
                    if bad == status
                )
                for status in (True, False)
            ]
            for key, values in facts.items()
        }
        methods["exact_marginals_dp"] = score(
            exact_marginals_step, scenario, facts, adverse, {"chk": likelihoods}, None
        )
        rows.append(
            {
                "workflow": workflow,
                "form": form,
                "read_cost": cost,
                "joint_distribution_value": exact_value,
                "single_check_probabilities": probabilities,
                "methods": methods,
            }
        )
    out = PROJECT / "sequential-development/diva-probability-control.json"
    write_json(out, {"upstream_commit": REVISION, "rows": rows})
    for row in rows:
        methods = " ".join(
            f"{key}={value['net_utility']:.3f}" for key, value in row["methods"].items()
        )
        print(
            row["workflow"],
            row["form"],
            row["read_cost"],
            methods,
            f"joint={row['joint_distribution_value']:.3f}",
        )


if __name__ == "__main__":
    main()
