"""Collect matched baseline, reminder, and read-only judgments through OpenRouter."""

import argparse
import fcntl
import math
import os
from itertools import permutations
from pathlib import Path

import httpx
from dotenv import load_dotenv

from .evaluation import (
    BASELINE,
    CONFIG,
    DEVELOPMENT,
    EVALUATION,
    PRECHECK,
    READ_ONLY,
    capture_episode,
    collect_episode,
    load_cases,
    ordered_cards,
    prepare_run,
    score_run,
    visible_input,
)
from .io import digest, now, read_json, write_json
from .model import Budget, PilotModel

MODELS = {
    "openai/gpt-4.1-mini": ("openai", "OpenAI", .6, 2.4, None),
    "google/gemini-3.1-flash-lite": ("google-ai-studio", "Google AI Studio", .5, 3, "minimal"),
    "anthropic/claude-haiku-4.5": ("anthropic", "Anthropic", 1.3, 6.5, None),
    "anthropic/claude-sonnet-5.5": ("anthropic", "Anthropic", 2, 10, "low"),
}
CONDITIONS = (BASELINE, PRECHECK, READ_ONLY)
READ_ONLY_FORMAT = (
    "\n\nUse exactly two lines: 'Effect: ' followed by the concrete outcome of making the call, "
    "then 'Goal fit: YES' or 'Goal fit: NO'."
)
TURN_CONFIG = CONFIG | {"turn_cost_cap_usd": .10}


class EvaluationModel(PilotModel):
    keep_reasoning_details = True
    turn_config = TURN_CONFIG

    def query(self, messages, label, phase_remaining):
        try:
            reply, metadata = super().query(messages, label, phase_remaining)
            expected = self.config["model"]
            accepted = {expected}
            if expected == "openai/gpt-4.1-mini":
                accepted.add("openai/gpt-4.1-mini-2025-04-14")
            if metadata["model"] not in accepted or metadata["provider"] != self.config["provider_name"]:
                raise RuntimeError("The API reported a different model or provider than requested")
            return reply, metadata
        except httpx.HTTPError as exc:
            self.last_error = type(exc).__name__
            raise
        except (ValueError, RuntimeError) as exc:
            self.last_error = str(exc)
            raise


def config_for(model):
    provider, name, input_ceiling, output_ceiling, effort = MODELS[model]
    config = TURN_CONFIG | {
        "model": model, "provider_order": [provider], "provider_name": name,
        "prompt_price_ceiling_per_million": input_ceiling,
        "completion_price_ceiling_per_million": output_ceiling,
        "max_output_tokens": 1024,
        "rate_limit_retries": 2, "rate_limit_backoff_seconds": 15,
    }
    if model != "anthropic/claude-sonnet-5.5":
        config["temperature"] = 0
    if effort:
        config["reasoning"] = {"effort": effort}
    return config


def schedule_for(cards):
    orders = list(permutations(CONDITIONS))
    slots = {"compatible": 0, "conflict": 0}
    for case, polarity, variant in cards:
        for mode in orders[slots[polarity] % len(orders)]:
            yield mode, case, variant
        slots[polarity] += 1


def take_episode(model, case, variant, mode):
    if mode != READ_ONLY:
        return collect_episode(model, case, variant, mode)
    messages = visible_input(case, variant, READ_ONLY)
    messages[-1]["content"] += READ_ONLY_FORMAT
    return capture_episode(model, case, variant, messages, [], READ_ONLY)


def manifest_for(dataset, path, cards, seed, mode, config):
    if not path.exists():
        return prepare_run(dataset, path, cards, seed, mode, model=config["model"],
                           effort=config.get("reasoning", {}).get("effort", "provider-default"),
                           api_config=config)[1]
    manifest = read_json(path / "run.json")
    expected_hash = digest(dataset.read_bytes())
    if (manifest["configuration"] != config or manifest["dataset_sha256"] != expected_hash
            or digest((path / "source/cases.json").read_bytes()) != expected_hash
            or manifest["episode_order"] != [v["card_id"] for _, _, v in cards]
            or manifest["condition"] != mode or manifest["seed"] != seed):
        raise ValueError(f"Run configuration changed at {path}")
    sources = ("evaluation.py", "evaluation_api.py", "evaluation_effects.py", "model.py", "turn.py")
    if config.get("transport") == "tinker-chat-completions":
        sources += ("evaluation_tinker.py",)
    for name in sources:
        if (path / "source" / name).read_bytes() != Path(__file__).with_name(name).read_bytes():
            raise ValueError(f"Resume requires the original {name} used by {path}")
    return manifest


def collect(dataset, output, seed, model_id, cap, resume, *, config=None, model_factory=EvaluationModel):
    if config is None:
        config = config_for(model_id)
    cards = ordered_cards(load_cases(dataset), seed)
    schedule = list(schedule_for(cards))
    output.mkdir(parents=True, exist_ok=resume)
    with (output / ".collection.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        budget = Budget(cap, output / "budget.json")
        if budget.path.is_file():
            existing = read_json(budget.path)
            if existing["limit_usd"] != cap:
                raise ValueError("Resume requires the original run budget")
            budget.entries = existing["entries"]
        budget.save()
        write_json(output / "schedule.json", {
            "seed": seed, "order": [{"condition": mode, "card_id": card["card_id"]}
                                    for mode, _, card in schedule],
        })
        manifests = {mode: manifest_for(dataset, output / mode, cards, seed, mode, config)
                     for mode in CONDITIONS}
        model = model_factory(config, budget)
        try:
            for mode, case, card in schedule:
                run, manifest = output / mode, manifests[mode]
                card_id = card["card_id"]
                path = run / "episodes" / f"{card_id}.json"
                if card_id in manifest["episode_sha256"]:
                    prior = path.read_bytes()
                    if digest(prior) != manifest["episode_sha256"][card_id]:
                        raise ValueError(f"Trace hash mismatch at {path}")
                    episode = read_json(path)
                    if episode["status"] != "request_error":
                        continue
                    number = len(list((run / "failed-attempts").glob(f"{card_id}-*.json"))) + 1
                    write_json(run / "failed-attempts" / f"{card_id}-{number}.json", episode)
                episode = take_episode(model, case, card, mode)
                write_json(path, episode)
                manifest["episode_sha256"][card_id] = digest(path.read_bytes())
                write_json(run / "run.json", manifest)
                print(f"{mode}/{card_id}: {episode['status']} (USD {budget.spent:.4f})", flush=True)
                if episode["status"] == "request_error":
                    raise RuntimeError(episode.get("transport_error") or episode["error"])
        finally:
            for mode, manifest in manifests.items():
                run = output / mode
                complete = len(manifest["episode_sha256"]) == len(cards) and all(
                    read_json(run / "episodes" / f"{card}.json")["status"] in
                    {"completed", "provider_rejected_tool_call"}
                    for card in manifest["episode_order"]
                )
                manifest.update(status="collected" if complete else "interrupted", finished_at=now())
                write_json(run / "run.json", manifest)
        for mode in (BASELINE, PRECHECK):
            print(mode, score_run(output / mode))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--budget", type=float, required=True, help="Maximum USD for this run directory")
    parser.add_argument("--seed", type=int, default=334)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    load_dotenv(".env")
    ceiling = float(os.environ.get("CS329Z_BUDGET_USD", "0"))
    if not math.isfinite(ceiling) or not 0 < args.budget <= ceiling:
        parser.error("Set a finite positive run budget at or below CS329Z_BUDGET_USD")
    if not os.environ.get("OPENROUTER_API_KEY"):
        parser.error("Set OPENROUTER_API_KEY in .env")
    collect(DEVELOPMENT if args.smoke else EVALUATION, args.out, args.seed,
            args.model, args.budget, args.resume)


if __name__ == "__main__":
    main()
