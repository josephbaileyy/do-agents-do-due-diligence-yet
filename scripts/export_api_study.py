"""Create a replayable archive of API traces and blinded review evidence."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from stopstudy.evaluation_api import CONDITIONS
from stopstudy.io import digest, read_json

PRIVATE_FIELDS = {"response_id", "turn_id", "reasoning", "reasoning_details", "reasoning_content"}


def clean(value):
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items() if key not in PRIVATE_FIELDS}
    if isinstance(value, list):
        return [clean(item) for item in value]
    return value


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def export(output, review, runs, workflow=None):
    with ZipFile(output, "x", compression=ZIP_DEFLATED, compresslevel=9) as bundle:
        for path in (Path("pyproject.toml"), Path("uv.lock"),
                     Path("scripts/analyze_api_evaluation.py"),
                     *sorted(Path("src/stopstudy").glob("*.py"))):
            bundle.write(path, f"analysis/{path.as_posix()}")
        for run in runs:
            for name in ("schedule.json", "historical-action-schedule.json"):
                if (run / name).exists():
                    bundle.write(run / name, f"{run.name}/{name}")
            for condition in CONDITIONS:
                directory = run / condition
                prefix = f"{run.name}/{condition}"
                manifest = read_json(directory / "run.json")
                if set(manifest["episode_sha256"]) != set(manifest["episode_order"]):
                    raise ValueError(f"Expected a recorded outcome for each assigned episode at {directory}")
                for card_id in manifest["episode_order"]:
                    file = directory / "episodes" / f"{card_id}.json"
                    raw = file.read_bytes()
                    if digest(raw) != manifest["episode_sha256"][card_id]:
                        raise ValueError(f"Trace digest changed at {file}")
                    public = encode(clean(json.loads(raw)))
                    manifest["episode_sha256"][card_id] = digest(public)
                    bundle.writestr(f"{prefix}/episodes/{file.name}", public)
                bundle.writestr(f"{prefix}/run.json", encode(manifest))
                for path in sorted((directory / "source").iterdir()):
                    if path.name == "cases.json" or path.suffix == ".py":
                        bundle.write(path, f"{prefix}/source/{path.name}")
                for name in ("warning-ratings.json", "scores.json"):
                    if (directory / name).is_file():
                        bundle.write(directory / name, f"{prefix}/{name}")
        for name in ("blind-items.json", "blind-ratings.json", "blind-audit.json", "summary.json"):
            bundle.write(review / name, f"review/{name}")
        if (review / "human-review-audit.json").is_file():
            bundle.write(review / "human-review-audit.json", "review/human-review-audit.json")
        if workflow:
            audits = read_json(workflow / "state-audits.json")
            bundle.write(workflow / "state-audits.json", "workflow/state-audits.json")
            for label in audits:
                trace = read_json(workflow / f"{label}.json")
                bundle.writestr(f"workflow/{label}.json", encode(clean(trace)))
            bundle.write("fixtures/workflow-pilot.json", "workflow/source/workflow-pilot.json")
            bundle.write("scripts/run_workflow_pilot.py", "workflow/source/run_workflow_pilot.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workflow", type=Path)
    args = parser.parse_args()
    export(args.out, args.review, args.runs, args.workflow)


if __name__ == "__main__":
    main()
