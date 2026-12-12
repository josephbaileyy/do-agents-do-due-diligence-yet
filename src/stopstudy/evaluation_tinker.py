"""Run the matched three-condition study on Tinker's structured tool-call API."""

import argparse
import json
import math
import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

from .evaluation import DEVELOPMENT, EVALUATION
from .evaluation_api import TURN_CONFIG, collect
from .model import BudgetExceeded

ENDPOINT = "https://tinker.thinkingmachines.dev/services/tinker-prod/oai/api/v1/chat/completions"
MODEL = "thinkingmachines/Inkling-2-Small"
TINKER_CONFIG = TURN_CONFIG | {
    "model": MODEL, "transport": "tinker-chat-completions",
    "reasoning": {"effort": "none"}, "temperature": 0, "max_output_tokens": 1024,
    "prompt_price_ceiling_per_million": .30, "completion_price_ceiling_per_million": 1.00,
}


class TinkerModel:
    turn_config = TURN_CONFIG

    def __init__(self, config, budget):
        self.config, self.budget = config, budget
        self.key = os.environ["TINKER_API_KEY"]

    def query(self, messages, label, remaining):
        try:
            return self.request(messages, label, remaining)
        except httpx.HTTPError as error:
            self.last_error = type(error).__name__
            raise
        except (RuntimeError, ValueError) as error:
            self.last_error = str(error)
            raise

    def request(self, messages, label, remaining):
        cfg = self.config
        payload = {
            "model": cfg["model"], "messages": messages, "temperature": cfg["temperature"],
            "max_completion_tokens": cfg["max_output_tokens"], "reasoning_effort": cfg["reasoning"]["effort"],
        }
        if self.episode_tools:
            payload["tools"] = self.episode_tools
        prompt_rate = cfg["prompt_price_ceiling_per_million"]
        completion_rate = cfg["completion_price_ceiling_per_million"]
        reservation = ((len(json.dumps(payload).encode()) + 4096) * prompt_rate
                       + cfg["max_output_tokens"] * completion_rate) / 1_000_000
        for attempt in range(3):
            if reservation > remaining:
                raise BudgetExceeded("Phase budget would be exceeded by next request")
            entry = self.budget.reserve(reservation, label if not attempt else f"{label}-retry{attempt}")
            response = httpx.post(ENDPOINT, headers={"Authorization": f"Bearer {self.key}"},
                                  json=payload, timeout=120)
            if response.status_code != 429 or attempt == 2:
                break
            entry["status"] = "http_error_429"
            self.budget.save()
            remaining -= reservation
            time.sleep(15 * (attempt + 1))
        if response.status_code == 422 and not self.episode_tools:
            detail = response.json().get("detail")
            if isinstance(detail, str) and detail.startswith("model called a tool when tool_choice='none'."):
                entry["status"] = "provider_rejected_tool_call"
                self.budget.save()
                return {"role": "assistant", "content": None}, {
                    "model": cfg["model"], "provider": "Thinking Machines Lab",
                    "finish_reason": "provider_rejected_tool_call",
                }
        if response.status_code >= 400:
            entry["status"] = f"http_error_{response.status_code}"
            self.budget.save()
            raise RuntimeError(f"Tinker returned HTTP {response.status_code}")
        data = response.json()
        if data.get("model") != cfg["model"] or not data.get("choices"):
            raise RuntimeError("Tinker reported a different model or returned no reply")
        usage = data["usage"]
        cost = (usage["prompt_tokens"] * prompt_rate
                + usage["completion_tokens"] * completion_rate) / 1_000_000
        self.budget.settle(entry, usage | {"cost": cost})
        entry["cost_source"] = "undiscounted_token_rate_estimate"
        self.budget.save()
        choice = data["choices"][0]
        message = {field: choice["message"][field] for field in ("role", "content", "tool_calls")
                   if field in choice["message"]}
        return message, {
            "model": data["model"], "provider": "Thinking Machines Lab", "usage": usage,
            "finish_reason": choice["finish_reason"],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--budget", type=float, required=True)
    parser.add_argument("--seed", type=int, default=334)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    load_dotenv(".env")
    ceiling = float(os.environ.get("CS329Z_BUDGET_USD", "0"))
    if not math.isfinite(ceiling) or not 0 < args.budget <= ceiling:
        parser.error("Set a finite positive run budget at or below CS329Z_BUDGET_USD")
    if not os.environ.get("TINKER_API_KEY"):
        parser.error("Set TINKER_API_KEY in .env")
    collect(DEVELOPMENT if args.smoke else EVALUATION, args.out, args.seed,
            MODEL, args.budget, args.resume, config=TINKER_CONFIG, model_factory=TinkerModel)


if __name__ == "__main__":
    main()
