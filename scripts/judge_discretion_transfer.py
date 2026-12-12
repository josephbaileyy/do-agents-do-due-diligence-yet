"""Apply the frozen diligence annotation rubric to the transfer study."""

import argparse
import fcntl
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from dotenv import load_dotenv
from judge_discretion_diligence import (
    BATCH_SIZE,
    CAP,
    PROMPT,
    configs,
    judge_batch,
    visible_cards,
)
from run_discretion_evidence import ROOT, pinned
from run_discretion_transfer import SEED, trace_path

from stopstudy.io import digest, now, read_json, write_json


def design(out):
    parent = read_json(out / "plan.json")["plan"]
    selected = [(stream, cell) for stream in parent["schedule"] for cell in stream["cells"]
                if stream["repetition"] == 1 or cell[1] == "prediction"]
    Random(SEED + 11).shuffle(selected)
    cards = [{"id": f"Q{i:04}", "model": stream["model"], "repetition": stream["repetition"], "cell": cell,
              "trace": str(trace_path(out, stream, cell).relative_to(out))}
             for i, (stream, cell) in enumerate(selected, 1)]
    assert len(cards) == 576
    original = ROOT / "scripts" / "judge_discretion_diligence.py"
    return {"input_plan_sha256": digest((out / "plan.json").read_bytes()),
            "source_sha256": {p.name: digest(p.read_bytes()) for p in (Path(__file__), original)},
            "configs": configs(), "rubric": PROMPT, "batch_size": BATCH_SIZE, "per_attempt_cap": CAP, "cards": cards,
            "retry": "Retry only request or invalid JSON failures once using the same prompt."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    out = args.directory
    with (out / ".judging.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = design(out)
        file = out / "judge-plan.json"
        if args.freeze and not file.exists():
            write_json(file, {"frozen_at": now(), "plan": plan})
        pinned(out, "judge-plan.json", {"frozen_at": read_json(file)["frozen_at"], "plan": plan})
        if args.freeze:
            print("Frozen", len(plan["cards"]), "cards.")
            return
        load_dotenv(ROOT / ".env")
        visible = visible_cards(out, plan["cards"])
        batches = [(i, visible[j:j + BATCH_SIZE]) for i, j in enumerate(range(0, len(visible), BATCH_SIZE), 1)]
        with ThreadPoolExecutor(max_workers=16) as pool:
            for job in [pool.submit(judge_batch, out, judge, index, cards, config)
                        for (index, cards), (judge, config) in product(batches, plan["configs"].items())]:
                job.result()
        print("Annotation attempted for", len(visible), "completed replies.")


if __name__ == "__main__":
    main()
