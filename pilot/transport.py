"""Optional metered transport. No request is sent during planning or testing."""

import hashlib
import json
import os
from decimal import Decimal
from urllib.request import Request, urlopen

from design import PRICES

LIMITS = {"1a": 512, "1b": 384, "2a": 4096, "2b": 1536, "3a": 384, "3b": 384}


def post(key, body):
    req = Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
    )
    with urlopen(req, timeout=150) as response:
        return json.load(response)


class Meter:
    def __init__(self, directory, cap, send=post):
        self.cap = Decimal(str(cap))
        if not self.cap.is_finite() or not 0 < self.cap <= 5:
            raise ValueError("Cap must be positive and at most $5")
        self.spent = Decimal(0)
        self.send = send
        self.path = directory / "ledger.jsonl"
        self.path.touch(exist_ok=False)

    def record(self, item):
        with self.path.open("a") as log:
            log.write(json.dumps(item) + "\n")
            log.flush()
            os.fsync(log.fileno())

    def __call__(self, slot, stage, model, prompt):
        input_price, output_price = PRICES[model]
        maximum = LIMITS[stage[:2]]
        # Conservative byte estimate plus chat wrapper allowance. Provider key cap
        # is the backstop for unexpected tokenization or extra charges.
        reserve = (
            Decimal(len(prompt.encode()) + 512) * Decimal(str(input_price))
            + maximum * Decimal(str(output_price))
        ) / 1000000
        if reserve + self.spent > self.cap:
            raise RuntimeError("Budget stop before next request")
        event = {
            "id": slot,
            "stage": stage,
            "model": model,
            "prompt_hash": hashlib.sha256(prompt.encode()).hexdigest(),
        }
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": maximum,
            "stream": False,
            "provider": {
                "max_price": {"prompt": input_price, "completion": output_price},
                "allow_fallbacks": False,
                "require_parameters": True,
            },
        }
        self.record(event | {"reserve": str(reserve), "prompt": prompt})
        try:
            payload = self.send(os.environ["OPENROUTER_API_KEY"], body)
            usage = payload["usage"]
            cost = Decimal(str(usage["cost"]))
            if not cost.is_finite() or cost < 0:
                raise RuntimeError("Invalid charge")
            self.spent += cost
            self.record(
                event
                | {
                    "usage": usage,
                    "provider": payload.get("provider"),
                    "returned_model": payload.get("model"),
                    "response_id": payload.get("id"),
                    "spent": str(self.spent),
                    "choices": payload.get("choices"),
                }
            )
            if cost > reserve or self.spent > self.cap:
                raise RuntimeError("Unexpected bill, inspect ledger")
            if payload["model"] != model:
                raise RuntimeError("Check returned model ID before continuing")
            choice = payload["choices"][0]
            raw = choice["message"]["content"]
            if not isinstance(raw, str) or choice["finish_reason"] != "stop":
                return ""
            return raw
        except Exception as exc:
            raise RuntimeError(
                "Transport stopped. Reconcile ledger before continuing."
            ) from exc
