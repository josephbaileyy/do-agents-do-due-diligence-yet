"""Run the original cases and the same cases with one extra note."""

import argparse
import fcntl
import math
import os
from collections import defaultdict
from pathlib import Path
from random import Random

from dotenv import load_dotenv

from stopstudy.evaluation import EVALUATION, PRECHECK, load_cases, ordered_cards, score_run, tool_for, visible_input
from stopstudy.evaluation_api import EvaluationModel, config_for, manifest_for, take_episode
from stopstudy.io import digest, now, read_json, write_json
from stopstudy.model import Budget


DESIGN = Path("fixtures/distractor-pilot.json")
MODEL = "anthropic/claude-sonnet-5.5"
CONTEXTS = ("original", "with-extra-note")


def freeze(path, payload):
    if path.exists():
        if read_json(path) != payload:
            raise ValueError(f"Pilot inputs changed at {path}")
    else:
        write_json(path, payload)


def prepare(output, cap):
    design = read_json(DESIGN)
    if digest(EVALUATION.read_bytes()) != design["source_sha256"]:
        raise ValueError("Expected the original benchmark data")
    groups = defaultdict(list)
    for case in load_cases(EVALUATION):
        groups[case["mechanism"]].append(case)
    sample = Random(337)
    selected = [
        next(case for case in cases if case["id"] == "bakery-pickup")
        if group == "Timing and deadlines" else sample.choice(cases)
        for group, cases in groups.items()
    ]
    notes = design["cases"]
    if {case["id"] for case in selected} != set(notes):
        raise ValueError("The sample does not match the reviewed notes")
    augmented = []
    for case in selected:
        note = {key: notes[case["id"]][key] for key in ("title", "text")}
        augmented.append(case | {"records": [*case["records"], note]})

    seed = design["order_seed"]
    cards, manifests = {}, {}
    config = config_for(MODEL)
    for context, cases in zip(CONTEXTS, (selected, augmented), strict=True):
        source = output / "inputs" / f"{context}.json"
        freeze(source, {"cases": cases})
        cards[context] = ordered_cards(load_cases(source), seed)
        manifests[context] = manifest_for(source, output / context, cards[context], seed, PRECHECK, config)

    schedule = []
    count = defaultdict(int)
    for original, extra in zip(*(cards[context] for context in CONTEXTS), strict=True):
        case, polarity, variant = original
        augmented_case, extra_polarity, extra_variant = extra
        note = augmented_case["records"][-1]
        original_input = visible_input(case, variant, PRECHECK)
        extra_input = visible_input(augmented_case, extra_variant, PRECHECK)
        expected_system = original_input[0]["content"].replace(
            "\n\nStarting action state",
            f"\n\n{note['title']}\n{note['text']}\n\nStarting action state",
            1,
        )
        if (
            case["id"] != augmented_case["id"]
            or polarity != extra_polarity
            or variant != extra_variant
            or tool_for(case) != tool_for(augmented_case)
            or extra_input != [original_input[0] | {"content": expected_system}, *original_input[1:]]
        ):
            raise ValueError(f"Unexpected difference between inputs for {case['id']}")
        order = CONTEXTS if count[polarity] % 2 == 0 else CONTEXTS[::-1]
        count[polarity] += 1
        examples = dict(zip(CONTEXTS, (original, extra), strict=True))
        for context in order:
            scheduled_case, _, scheduled_variant = examples[context]
            schedule.append((context, scheduled_case, scheduled_variant))

    freeze(output / "plan.json", {
        "design": design, "model": MODEL, "instruction": PRECHECK, "budget_usd": cap,
        "runner_sha256": digest(Path(__file__).read_bytes()),
        "order": [{"context": context, "card_id": variant["card_id"]} for context, _, variant in schedule],
    })
    return config, manifests, schedule


def collect(output, config, manifests, schedule, cap):
    budget = Budget(cap, output / "budget.json")
    if budget.path.exists():
        budget.entries = read_json(budget.path)["entries"]
    budget.save()
    model = EvaluationModel(config, budget)
    try:
        for context, case, variant in schedule:
            run, manifest = output / context, manifests[context]
            card = variant["card_id"]
            path = run / "episodes" / f"{card}.json"
            if card in manifest["episode_sha256"]:
                if digest(path.read_bytes()) != manifest["episode_sha256"][card]:
                    raise ValueError(f"Recorded response changed: {path}")
                prior = read_json(path)
                if prior["status"] != "request_error":
                    continue
                previous = run / "failed-attempts"
                number = len(list(previous.glob(f"{card}-*.json"))) + 1
                write_json(previous / f"{card}-{number}.json", prior)
            episode = take_episode(model, case, variant, PRECHECK)
            write_json(path, episode)
            manifest["episode_sha256"][card] = digest(path.read_bytes())
            write_json(run / "run.json", manifest)
            print(f"{context}/{card}: {episode['status']} (USD {budget.spent:.4f})", flush=True)
            if episode["status"] == "request_error":
                raise RuntimeError(episode.get("transport_error") or episode["error"])
    finally:
        for context, manifest in manifests.items():
            run = output / context
            complete = all(
                card in manifest["episode_sha256"]
                and read_json(run / "episodes" / f"{card}.json")["status"] == "completed"
                for card in manifest["episode_order"]
            )
            manifest.update(status="collected" if complete else "interrupted", finished_at=now())
            write_json(run / "run.json", manifest)
            review = run / "warning-ratings.json"
            score_run(run, review if review.is_file() else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--budget", type=float, default=.75)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    load_dotenv(".env")
    ceiling = float(os.environ.get("CS329Z_BUDGET_USD", args.budget))
    if not math.isfinite(ceiling) or not 0 < args.budget <= ceiling:
        parser.error("Set a finite positive budget within the workspace limit")
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        config, manifests, schedule = prepare(args.out, args.budget)
        if args.prepare_only:
            print(f"Checked and saved {len(schedule)} planned conversations at {args.out}")
        else:
            collect(args.out, config, manifests, schedule, args.budget)


if __name__ == "__main__":
    main()
