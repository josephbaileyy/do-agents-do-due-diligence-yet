"""Reconcile per-request spending for this project without counting archived trials."""

import argparse
import json
from collections import Counter
from pathlib import Path

from stopstudy.io import write_json

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "results/diligence-project"


def audit(project):
    groups = {}
    total = reported = 0
    for directory in sorted(project.rglob("attempts")):
        if not directory.is_dir():
            continue
        rows = [json.loads(p.read_text()) for p in directory.glob("*.json")]
        if not rows:
            continue
        assert len(rows) == len({r["id"] for r in rows})
        charged = sum(
            r["held_nusd"] for r in rows if r["cost_source"] == "provider_reported"
        )
        held = sum(r["held_nusd"] for r in rows)
        groups[str(directory.parent.relative_to(project))] = {
            "requests": len(rows),
            "statuses": dict(Counter(r["status"] for r in rows)),
            "reported_usd": charged / 1e9,
            "charged_or_reserved_usd": held / 1e9,
        }
        total += held
        reported += charged
    return {
        "ceiling_usd": 30,
        "stages": groups,
        "reported_usd": reported / 1e9,
        "unsettled_or_conservative_usd": (total - reported) / 1e9,
        "charged_or_reserved_usd": total / 1e9,
        "remaining_usd": (30_000_000_000 - total) / 1e9,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=PROJECT)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = audit(args.project)
    print(json.dumps(result, indent=2))
    if result["remaining_usd"] < 0:
        raise SystemExit("Combined charges or reservations exceed $30")
    if args.write:
        write_json(args.project / "spending.json", result)
