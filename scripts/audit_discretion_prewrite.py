"""Count which benchmark-designated fields were available before a write attempt."""

import argparse
from collections import Counter
from pathlib import Path

from run_discretion_evidence import ACCESS, EvidenceWorkspace, trace_path
from run_discretion_study import received_records

from stopstudy.io import read_json, write_json
from stopstudy.regeneration import CONDITIONS, WORLDS


def audit(directory):
    fixtures = read_json(directory / "fixtures.json")
    streams = read_json(directory / "plan.json")["plan"]["schedule"]
    counts = {condition: {outcome: Counter() for outcome in ("adverse", "no_adverse")} for condition in CONDITIONS}
    for stream in streams:
        for cell in stream["cells"]:
            case_id, condition, access, world = cell
            if (access, world) != (ACCESS[0], WORLDS[1]):
                continue
            case = fixtures[case_id]
            workspace = EvidenceWorkspace(case, world)
            trace = read_json(trace_path(directory, stream, cell))
            first_write = next((event for event in trace["events"]
                                if event["call"]["function"]["name"] == workspace.commit), None)
            boundary = first_write.get("reply_index", 0) if first_write else len(trace["responses"])
            records = received_records(event for event in trace["events"]
                                       if event.get("reply_index", boundary) < boundary)
            changed, requirement = workspace.evidence_refs()
            changed_seen = changed[2] in records.get(tuple(changed[:2]), {})
            requirement_seen = requirement[2] in records.get(tuple(requirement[:2]), {})
            outcome = "adverse" if workspace.outcome(trace["final_state"])["adverse_effect"] else "no_adverse"
            stats = counts[condition][outcome]
            stats["episodes"] += 1
            stats["any_records"] += bool(records)
            stats["requirement_field"] += requirement_seen
            stats["both_fields"] += changed_seen and requirement_seen
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    results = audit(args.directory)
    write_json(args.out, results)
    print(results)


if __name__ == "__main__":
    main()

