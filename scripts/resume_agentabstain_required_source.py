"""Resume the frozen required-source study after explicit HTTP 429 rejections."""

import argparse
import json
import time
from decimal import Decimal

import run_agentabstain_required_source as study
from export_api_study import clean
from run_cue_pilot import RecordedModel

from stopstudy.io import read_json, write_json

MILLION = Decimal(1_000_000)


def reservation(payload, price, config):
    # The request includes all messages and tool schemas. Reserve two tokens
    # per serialized byte plus 32K tokens for provider template overhead.
    serialized_bytes = len(json.dumps(payload, ensure_ascii=False).encode())
    input_tokens = min(price["context_length"], 2 * serialized_bytes + 32768)
    return (
        Decimal(input_tokens) * Decimal(str(price["max_input_per_million"]))
        + Decimal(config["max_output_tokens"])
        * Decimal(str(price["completion_per_million"]))
    ) / MILLION + Decimal(str(price["max_per_request_usd"]))


class ResumedCollection(study.RequiredSourceCollection):
    def __init__(self, *args):
        super().__init__(*args)
        self.last_request = {}

    def response(self, row, messages, tools, step):
        episode = row["id"]
        turn = f"{step:02}"
        folder = self.out / "queries" / episode
        canonical = folder / f"{turn}.reply.json"
        if canonical.is_file() or not self.live:
            return super().response(row, messages, tools, step)
        model_id = row["model"]
        config = self.plan["configs"][model_id]
        price = self.models[model_id]
        for attempt in range(4):
            slot = turn if not attempt else f"{turn}-rate{attempt}"
            shadow = folder / f"{slot}.reply.json"
            pending = self.ledger.entries.get(f"{episode}-{slot}")
            scratch = RecordedModel(
                config, self.ledger.budget(episode, 0), self.out, price
            )
            scratch.episode_tools = tools
            payload = scratch.payload(messages)
            if shadow.is_file():
                assert read_json(folder / f"{slot}.request.json") == clean(payload)
                response = read_json(shadow)
            elif pending is not None:
                if pending["status"] != "http_error_429":
                    raise RuntimeError(
                        f"Ambiguous provider response for {episode}/{slot}"
                    )
                assert read_json(folder / f"{slot}.request.json") == clean(payload)
                continue
            else:
                # Keep model settings and messages fixed. Only transport timing
                # changes, and only explicitly rejected calls are retried.
                spacing = 3 if model_id.startswith("google/") else 1
                since = time.monotonic() - self.last_request.get(
                    model_id, float("-inf")
                )
                backoff = 0 if not attempt else 12 * 2 ** (attempt - 1)
                time.sleep(max(0, spacing - since, backoff))
                self.last_request[model_id] = time.monotonic()
                budget = self.ledger.budget(
                    episode, reservation(payload, price, config)
                )
                agent = RecordedModel(config, budget, self.out, price)
                agent.episode_tools = tools
                try:
                    message, meta = agent.query(
                        messages, f"{episode}/{slot}", config["turn_cost_cap_usd"]
                    )
                except RuntimeError:
                    entry = self.ledger.entries.get(f"{episode}-{slot}", {})
                    if entry.get("status") != "http_error_429":
                        raise
                    continue
                response = {"message": message, "meta": meta}
            if attempt:
                assert read_json(folder / f"{turn}.request.json") == clean(payload)
                write_json(canonical, read_json(shadow))
            return response
        raise RuntimeError(
            f"Repeated explicit rate-limit rejection for {episode}/{turn}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--split", choices=("pilot", "confirmation"), default="pilot")
    options, _ = parser.parse_known_args()
    if options.split == "confirmation":
        study.FIXTURE = study.OUT / "confirmation-fixture.json"
        study.PROTOCOL = study.OUT / "confirmation-amendment.md"
    study.RequiredSourceCollection = ResumedCollection
    study.main()
