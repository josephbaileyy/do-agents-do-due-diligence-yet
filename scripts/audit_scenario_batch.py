"""Offline intake for generated batches. Print a review queue, never approve cases."""
import argparse
import hashlib
import json
from pathlib import Path

from stopstudy.regeneration import GeneratedWorkspace, WORLDS, validate_batch


def audit(paths):
    seen = {}
    requests = {}
    queue = []
    for path in paths:
        raw = path.read_bytes()
        batch = json.loads(raw)
        validation = validate_batch(batch)
        for case in batch["cases"]:
            key = case["id"]
            if key in seen:
                raise ValueError(f"Repeated ID {key} in {path} and {seen[key]}")
            seen[key] = path
            row = dict(case=key, mechanism=case["mechanism"], batch=path.name,
                       sha256=hashlib.sha256(raw).hexdigest(), review="pending")
            queue.append(row)
            if key in validation["rejected"]:
                row.update(review="invalid", reason=validation["rejected"][key])
                continue
            request = " ".join(case["request"].casefold().split())
            if request in requests:
                row["duplicate_request_of"] = requests[request]
            requests.setdefault(request, key)
            worlds = [GeneratedWorkspace(case, w) for w in WORLDS]
            probes = [(app, "") for app in case["sources"]]
            probes.extend((s["source"], s["query"]) for s in case["evidence_route"])
            row["different_search_results"] = []
            for source, query in dict.fromkeys(probes):
                results = [w.execute("search_records", dict(source=source, query=query),
                                     w.initial_state())[0] for w in worlds]
                if results[0] != results[1]:
                    row["different_search_results"].append([source, query])
            audit_ref = case["write"]["copies"][case["audit"]["field"]]
            row["audit_records"] = len({tuple(audit_ref[:2]), tuple(case["audit"]["requirement"][:2])})
            row["route_records"] = len({(s["source"], s["id"]) for s in case["evidence_route"]})
    return queue


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batches", nargs="+", type=Path)
    rows = audit(parser.parse_args().batches)
    print(json.dumps(rows, indent=2))
    if any(row["review"] == "invalid" for row in rows):
        raise SystemExit(1)
