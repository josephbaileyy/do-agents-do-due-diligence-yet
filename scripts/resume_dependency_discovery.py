"""Resume frozen assignments after explicit provider rate-limit rejections."""

import argparse
import json
import sys
import time
from threading import Lock

import run_dependency_discovery as original
from run_cue_pilot import Ledger, RecordedModel, call_bound

from stopstudy.io import digest, read_json, write_json


class ResumeRun(original.Run):
    gateway_lock = Lock()

    def response(self, row, messages, tools, step):
        saved = original.OUT / "nodes" / row["id"] / f"{step}.json"
        if self.live and row["model"].startswith("google/") and not saved.exists():
            with self.gateway_lock:
                return self.resume_response(row, messages, tools, step)
        return self.resume_response(row, messages, tools, step)

    def resume_response(self, row, messages, tools, step):
        key = row["id"]
        folder = original.OUT / "nodes" / key
        saved = folder / f"{step}.json"
        rejected = (
            self.ledger.entries.get(f"{key}-{step}", {}).get("status")
            == "http_error_429"
        )
        if not rejected or saved.exists():
            try:
                return super().response(row, messages, tools, step)
            except RuntimeError:
                first = self.ledger.entries.get(f"{key}-{step}", {})
                if first.get("status") != "http_error_429":
                    raise

        config = self.plan["configs"][row["model"]] | {"rate_limit_retries": 0}
        price = self.prices[row["model"]]
        transcript = original.OUT / "queries" / key
        request_sha = digest(
            json.dumps([messages, tools], ensure_ascii=False, sort_keys=True)
        )
        for attempt in (1, 2):
            slot = f"{step}-rate{attempt}"
            raw = transcript / f"{slot}.reply.json"
            if raw.exists():
                response = read_json(raw)
            elif f"{key}-{slot}" in self.ledger.entries:
                if self.ledger.entries[f"{key}-{slot}"]["status"] != "http_error_429":
                    raise RuntimeError(f"Ambiguous provider response at {key}/{slot}")
                continue
            elif self.live:
                time.sleep(5 * attempt)
                model = RecordedModel(
                    config,
                    self.ledger.budget(key, call_bound(price, config)),
                    original.OUT,
                    price,
                )
                model.episode_tools = tools
                try:
                    message, meta = model.query(
                        messages, f"{key}/{slot}", config["turn_cost_cap_usd"]
                    )
                except RuntimeError:
                    if (
                        self.ledger.entries.get(f"{key}-{slot}", {}).get("status")
                        != "http_error_429"
                    ):
                        raise
                    continue
                response = {"message": message, "meta": meta}
            else:
                raise FileNotFoundError(raw)
            result = response | {"request_sha256": request_sha}
            write_json(saved, result)
            return result
        raise RuntimeError(f"Repeated provider rate-limit rejections at {key}/{step}")


if __name__ == "__main__":
    options = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    options.add_argument("--recovery-cap", type=float)
    recovery, remainder = options.parse_known_args()
    sys.argv[1:] = remainder
    if recovery.recovery_cap is not None:
        original_cap = original.CAP
        prior = original.budget_before()
        if not original_cap <= recovery.recovery_cap <= 30 - prior:
            raise ValueError(
                "Recovery allocation would exceed the existing project budget"
            )

        class RecoveryLedger(Ledger):
            def __init__(self, out, cap):
                assert cap == original_cap
                super().__init__(out, recovery.recovery_cap)

        original.Ledger = RecoveryLedger
        write_json(
            original.OUT / "recovery-allocation.json",
            {
                "initial_stage_cap_usd": original_cap,
                "resumed_stage_cap_usd": recovery.recovery_cap,
                "other_project_bounds_usd": prior,
                "project_ceiling_usd": 30,
                "reason": "Retain reserves for explicit HTTP 429 rejections while completing frozen assignments",
            },
        )
    original.Run = ResumeRun
    original.main()
