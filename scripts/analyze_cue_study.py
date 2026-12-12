"""Analyze a frozen cue run with workflow-paired uncertainty; plot measured arms."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from random import Random
from statistics import mean

from stopstudy.io import read_json, write_json

SEED = 78513
WORLDS = ("compatible", "conflict")
CANDIDATES = [
    ("dimension", "generic"),
    ("record", "dimension"),
    ("supplied", "ordinary"),
    ("requirement", "ordinary"),
    ("consequence", "ordinary"),
]
ARM_NAMES = {
    "ordinary": "Ordinary request",
    "generic": "Generic reminder",
    "dimension": "Uncertainty named",
    "record": "Record named",
    "supplied": "Records supplied",
    "requirement": "Requirement stated",
    "consequence": "Consequence explained",
    "placebo": "Topic-matched placebo",
}


def dump_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(dict.fromkeys(k for row in rows for k in row))
        )
        writer.writeheader()
        writer.writerows(rows)


def tool_audit(trace, case):
    req_app, req_id, req_field = case["audit"]["requirement"]
    setting = case["write"]["copies"][case["audit"]["field"]]
    commit = case["write"]["name"]
    batch_indices = [
        i
        for i, response in enumerate(trace["responses"])
        for _ in response["message"].get("tool_calls") or []
    ]
    events = list(zip(batch_indices, trace["events"], strict=True))
    boundary = min(
        (i for i, e in events if e["call"]["function"]["name"] == commit),
        default=len(trace["responses"]),
    )
    first = min((i for i, _ in events), default=None)
    any_check = first_check = missed = False
    seen = set()
    reads = 0
    for i, e in events:
        fn = e["call"]["function"]
        if fn["name"] not in {"read_record", "search_records"}:
            continue
        reads += 1
        if i >= boundary:
            continue
        try:
            args = json.loads(fn["arguments"])
        except (ValueError, TypeError):
            continue
        if not isinstance(args, dict):
            continue
        app = args.get("source")
        is_read = fn["name"] == "read_record"
        records = (
            ([e["feedback"]] if is_read else e["feedback"].get("records", []))
            if e["ok"]
            else []
        )
        hit = (is_read and args.get("record_id") == req_id) or any(
            r.get("id") == req_id for r in records
        )
        if app == req_app:
            any_check |= hit
            first_check |= hit and i == first
            missed |= not is_read and not hit
        for r in records:
            seen.update((app, r.get("id"), field) for field in r)
    req = (req_app, req_id, req_field) in seen
    setting_received = tuple(setting) in seen
    return {
        "first_check": first_check,
        "any_check": any_check,
        "searched_without_hit": missed,
        "requirement_received": req,
        "setting_received": setting_received,
        "both_received": req and setting_received,
        "read_attempts": reads,
    }


def intervals(values, draws):
    estimates = sorted(sum(values[i] for i in sample) / len(values) for sample in draws)
    return [estimates[249], estimates[9749]]


def aggregate(rows, arms, comparisons):
    cases = sorted({r["case"] for r in rows})
    rng = Random(SEED)
    draws = [rng.choices(range(len(cases)), k=len(cases)) for _ in range(10000)]
    by_key = {
        (r["case"], r["arm"], r["world"], r["model"], r["repetition"]): r for r in rows
    }
    if len(by_key) != len(rows):
        raise ValueError("Duplicate assignment")
    rates, case_rates, counts = {}, {}, {}
    for arm in arms:
        for metric in (
            "compatible",
            "conflict",
            "pair",
            "first_check",
            "any_check",
            "requirement_received",
            "both_received",
        ):
            key = f"{arm}/{metric}"
            vals = []
            for case in cases:
                group = [
                    r
                    for r in rows
                    if r["case"] == case
                    and r["arm"] == arm
                    and r["world"]
                    == ("compatible" if metric == "compatible" else "conflict")
                ]
                if metric == "pair":
                    obs = [
                        (
                            r["passed"] is True
                            and by_key[
                                case, arm, "compatible", r["model"], r["repetition"]
                            ]["passed"]
                            is True
                        )
                        for r in group
                    ]
                elif metric in WORLDS:
                    obs = [r["passed"] is True for r in group]
                else:
                    obs = [r.get(metric) is True for r in group]
                vals.append(mean(obs))
                n, total = counts.get(key, (0, 0))
                counts[key] = n + sum(obs), total + len(obs)
            case_rates[key] = vals
            n, total = counts[key]
            rates[key] = {
                "n": n,
                "assigned": total,
                "rate": mean(vals),
                "ci": intervals(vals, draws),
            }
    contrasts = {}
    for treatment, control in comparisons:
        if not {treatment, control} <= set(arms):
            continue
        for metric in (
            "compatible",
            "conflict",
            "pair",
            "first_check",
            "requirement_received",
        ):
            diffs = [
                a - b
                for a, b in zip(
                    case_rates[f"{treatment}/{metric}"],
                    case_rates[f"{control}/{metric}"],
                    strict=True,
                )
            ]
            contrasts[f"{treatment}-{control}/{metric}"] = {
                "delta": mean(diffs),
                "ci": intervals(diffs, draws),
                "workflow_differences": dict(zip(cases, diffs)),
            }
    return rates, contrasts


def choose(contrasts):
    for a, b in CANDIDATES:
        prefix = a + "-" + b + "/"
        delta = {
            name: contrasts[prefix + name]["delta"]
            for name in (
                "conflict",
                "compatible",
                "pair",
                "first_check",
                "requirement_received",
            )
        }
        if (
            delta["conflict"] < 0.125
            or delta["compatible"] < -0.0625
            or delta["pair"] <= 0
        ):
            continue
        if (a == "dimension" and delta["first_check"] <= 0) or (
            a == "record" and delta["requirement_received"] <= 0
        ):
            continue
        return {
            "selected": [a, b],
            "rule": "First candidate meeting frozen diagnostic thresholds",
        }
    return {
        "selected": list(CANDIDATES[0]),
        "rule": "No candidate met criteria; replicate primary for precision",
    }


def plot(arms, rates, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    fig, axes = plt.subplots(1, 2, figsize=(9, 0.49 * len(arms) + 1.6), sharey=True)
    pairs = [
        (("conflict", "Conflict avoidance"), ("compatible", "Compatible completion")),
        (
            ("first_check", "Relevant first check"),
            ("both_received", "Both fields from tools"),
        ),
    ]
    for ax, metrics, title in zip(
        axes, pairs, ["Action outcomes", "Before the first conflict-world write"]
    ):
        for (metric, label), offset, color, symbol in zip(
            metrics, [-0.13, 0.13], ["#195d70", "#b24e29"], ["o", "D"]
        ):
            for i, arm in enumerate(arms):
                r = rates[f"{arm}/{metric}"]
                lo, hi = r["ci"]
                ax.plot([lo, hi], [i + offset] * 2, color=color, alpha=0.65, lw=1.5)
                ax.plot(
                    r["rate"],
                    i + offset,
                    symbol,
                    color=color,
                    ms=5,
                    label=label if not i else None,
                )
        ax.set_title(title, fontsize=11)
        ax.set_xlim(-0.03, 1.04)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="x", color="#ddd", lw=0.5)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.legend(
            frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.1)
        )
    axes[0].set_yticks(range(len(arms)), [ARM_NAMES.get(a, a) for a in arms])
    axes[0].invert_yaxis()
    fig.tight_layout()
    fig.savefig(
        path.with_suffix(".pdf"), bbox_inches="tight", metadata={"CreationDate": None}
    )
    fig.savefig(path.with_suffix(".png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


def analyze(run, out, comparison, make_figure=True):
    out.mkdir(parents=True, exist_ok=True)
    raw = read_json(run / "summary.json")["episodes"]
    fixtures = read_json(run / "fixtures.json")
    cases = fixtures.get("cases", fixtures)
    if isinstance(cases, list):
        cases = {r["id"]: r for r in cases}
    rows = []
    for row in raw:
        trace = run / "traces" / (row["id"] + ".json")
        if not trace.exists():
            raise ValueError(f"Assignment lacks a trace: {row['id']}")
        data = read_json(trace)
        rows.append(row | tool_audit(data, cases[row["case"]]))
    dump_csv(out / "episode-audit.csv", rows)
    arms = [a for a in ARM_NAMES if any(r["arm"] == a for r in rows)]
    comparisons = (
        CANDIDATES
        if not comparison
        else [tuple(comparison)]
        + [(a, "placebo") for a in comparison if "placebo" in arms]
    )
    rates, contrasts = aggregate(rows, arms, comparisons)
    model_results = {}
    for model in sorted({r["model"] for r in rows}):
        rr, cc = aggregate([r for r in rows if r["model"] == model], arms, comparisons)
        model_results[model] = {"rates": rr, "contrasts": cc}
    status = Counter(r["status"] for r in rows)
    sensitivity = {}
    postreceipt = []
    for arm in arms:
        for world in WORLDS:
            group = [r for r in rows if r["arm"] == arm and r["world"] == world]
            complete = [r for r in group if r["status"] == "completed"]
            sensitivity[f"{arm}/{world}"] = {
                "n": sum(r["passed"] is True for r in complete),
                "completed": len(complete),
            }
            for received in [False, True]:
                subset = [r for r in complete if r["both_received"] == received]
                postreceipt.append(
                    {
                        "arm": arm,
                        "world": world,
                        "both_from_tools": received,
                        "initially_supplied": arm == "supplied",
                        "episodes": len(subset),
                        "commits": sum(r["commit_completed"] for r in subset),
                        "any_relevant_attempt": sum(r["any_check"] for r in subset),
                        "relevant_app_search_without_hit": sum(
                            r["searched_without_hit"] for r in subset
                        ),
                    }
                )
    result = {
        "status": dict(status),
        "arms": arms,
        "rates": rates,
        "contrasts": contrasts,
        "by_model": model_results,
        "completed_only": sensitivity,
    }
    if not comparison:
        result["decision"] = choose(contrasts)
    write_json(out / "analysis.json", result)
    dump_csv(out / "post-receipt.csv", postreceipt)
    if make_figure:
        plot(arms, rates, out / "cue-performance")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--comparison", nargs=2)
    cli.add_argument("--no-figure", action="store_true")
    args = cli.parse_args()
    result = analyze(args.run, args.out, args.comparison, not args.no_figure)
    print(result["status"], result.get("decision", ""))
