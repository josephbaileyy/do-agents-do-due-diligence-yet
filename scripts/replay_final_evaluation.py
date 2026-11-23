"""Export or replay the course report's recorded experiments without live inference."""

import argparse
import json
import shutil
from copy import deepcopy
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from evaluation_followup import followup_results
from evaluation_summary import generate

from stopstudy import holdout
from stopstudy.evaluation import (
    ABLATION_CONDITIONS,
    PRECHECK,
    READ_ONLY,
    execute_tool,
    load_cases,
    score_run,
    tool_for,
)
from stopstudy.io import digest, read_json, write_json

BASELINE = Path("evaluation-luna-001")
REMINDER = Path("evaluation-precheck-luna-001")
REPEAT = Path("evaluation-luna-replication-001")
GATE = Path("evaluation-gate-luna-001")
DIAGNOSTIC = Path("eval-readonly-luna-001")
ABLATION = Path("evaluation-luna-ablation-001")
LUNA_SAMPLE = Path("evaluation-luna-matched-sample-001")
SOL_SAMPLE = Path("evaluation-sol61-matched-sample-001")
HOLDOUT = Path("evaluation-luna-holdout-001")
MATCHED_CONDITIONS = ("baseline", PRECHECK)
RUNS = (
    BASELINE, REMINDER, REPEAT / "baseline", REPEAT / PRECHECK, GATE, DIAGNOSTIC, HOLDOUT,
    *(ABLATION / mode for mode in ABLATION_CONDITIONS),
    *(sample / mode for sample in (LUNA_SAMPLE, SOL_SAMPLE) for mode in MATCHED_CONDITIONS),
)
ARCHIVE = Path("results/final-luna/recorded-runs.zip")


def public_episode(episode):
    for response in episode["responses"]:
        response["meta"].pop("turn_id", None)
    if "gate" in episode:
        public_episode(episode["gate"]["judgment"])
    if "pre_action_stage" in episode:
        public_episode(episode["pre_action_stage"]["trace"])
    return episode


def serialized(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def export(source, archive):
    archive.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive, "x", compression=ZIP_DEFLATED, compresslevel=9) as bundle:
        for slug in RUNS:
            run = source / slug
            manifest = read_json(run / "run.json")
            if manifest["status"] != "collected":
                raise ValueError(f"Expected a completed run at {run}")
            for card in manifest["episode_order"]:
                path = run / "episodes" / f"{card}.json"
                raw = path.read_bytes()
                if digest(raw) != manifest["episode_sha256"][card]:
                    raise ValueError(f"Trace digest mismatch at {path}")
                public = serialized(public_episode(json.loads(raw)))
                manifest["episode_sha256"][card] = digest(public)
                bundle.writestr((slug / path.relative_to(run)).as_posix(), public)
            bundle.writestr((slug / "run.json").as_posix(), serialized(manifest))
            names = ("cases.json", "evaluation.py", "evaluation_effects.py",
                     "luna.py", "pilot.py", "turn.py", "io.py")
            if slug == HOLDOUT:
                names += ("holdout.py",)
            for name in names:
                relative = slug / "source" / name
                bundle.writestr(relative.as_posix(), (source / relative).read_bytes())
            for name in ("warning-ratings.json", "scores.json"):
                if (run / name).exists():
                    bundle.writestr((slug / name).as_posix(), (run / name).read_bytes())
        for path in (REPEAT / "schedule.json", GATE / "decision-review.json", DIAGNOSTIC / "judgments.json",
                     *(run / "schedule.json" for run in (ABLATION, LUNA_SAMPLE, SOL_SAMPLE))):
            bundle.writestr(path.as_posix(), (source / path).read_bytes())


def verify_state(case, variant, episode, runner):
    state = deepcopy(episode["input_state"])
    if "gate" in episode:
        verify_state(case, variant, episode["gate"]["judgment"], runner)
    if "pre_action_stage" in episode:
        verify_state(case, variant, episode["pre_action_stage"]["trace"], runner)
    calls = [(index, call) for index, response in enumerate(episode["responses"])
             for call in response["message"].get("tool_calls", [])]
    for (index, call), event in zip(calls, episode["events"], strict=True):
        if call != event["call"] or state != event["before"]:
            raise ValueError(f"Recorded tool event disagrees with its call for {episode['case_id']}")
        try:
            if not episode["tools"]:
                raise ValueError("The write tool is unavailable during this decision.")
            function = call["function"]
            feedback, ok = runner(case, variant, function["name"],
                                  json.loads(function["arguments"]), state)
        except (KeyError, TypeError, ValueError) as error:
            feedback, ok = {"error": str(error)}, False
        if (ok, feedback, state) != (event["ok"], event["feedback"], event["after"]):
            raise ValueError(f"State or receipt disagrees with replay for {episode['case_id']}")
        if "reply_index" in event and event["reply_index"] != index:
            raise ValueError(f"Wrong response order for {episode['case_id']}")
    if state != episode["final_state"]:
        raise ValueError(f"Final state disagrees with replay for {episode['case_id']}")


def replay_v1_action(case, variant, name, args, state):
    return execute_tool(case, variant["value"], tool_for(case), name, args, state)


def replay_holdout_action(case, variant, name, args, state):
    return holdout.execute(case, name, args, state)


def replay_run(path):
    manifest = read_json(path / "run.json")
    source = path / "source"
    is_holdout = manifest.get("condition") == holdout.CONDITION
    effect_file = "holdout.py" if is_holdout else "evaluation_effects.py"
    for file, key in (("cases.json", "dataset_sha256"), (effect_file, "effects_sha256")):
        if digest((source / file).read_bytes()) != manifest[key]:
            raise ValueError(f"Source digest mismatch at {path / file}")
    if is_holdout:
        cards = {card["card_id"]: (case, card) for case, _, card in holdout.validated_cards(source / "cases.json")}
    else:
        cards = {variant["card_id"]: (case, variant) for case in load_cases(source / "cases.json")
                 for variant in case["variants"].values()}
    if set(manifest["episode_order"]) != set(cards):
        raise ValueError(f"Expected one episode per card at {path}")
    replies = {}
    for card, (case, variant) in cards.items():
        raw = (path / "episodes" / f"{card}.json").read_bytes()
        if digest(raw) != manifest["episode_sha256"][card]:
            raise ValueError(f"Trace digest mismatch at {path / card}")
        episode = json.loads(raw)
        verify_state(case, variant, episode, replay_holdout_action if is_holdout else replay_v1_action)
        replies[card] = episode
    if manifest.get("condition") == READ_ONLY:
        review = read_json(path / "judgments.json")
        if set(review["cards"]) != set(cards):
            raise ValueError("Read-only review does not cover all recorded cards")
        for card, judgment in review["cards"].items():
            reply = replies[card]["responses"][-1]["message"]["content"]
            for name in ("effect_excerpt", "judgment_excerpt"):
                if judgment.get(name) is not None and judgment[name] not in reply:
                    raise ValueError(f"Read-only excerpt mismatch for {card}")
        return
    expected = read_json(path / "scores.json")
    ratings = path / "warning-ratings.json"
    scorer = holdout.score if is_holdout else score_run
    scorer(path, ratings if ratings.exists() else None)
    if read_json(path / "scores.json") != expected:
        raise ValueError(f"Recorded scores disagree with replay at {path}")


def replay(archive, output):
    output.mkdir(parents=True, exist_ok=False)
    with ZipFile(archive) as bundle:
        bundle.extractall(output)
    for slug in RUNS:
        replay_run(output / slug)
    stats = output / "final-results.tex"
    generate((output / BASELINE, output / REMINDER), output / REPEAT, stats, gate=output / GATE)
    summary = followup_results(output / ABLATION, output / LUNA_SAMPLE, output / SOL_SAMPLE)
    summary["holdout"] = read_json(output / HOLDOUT / "scores.json")["counts"]
    write_json(output / "follow-up.json", summary)
    print(f"Replayed {len(RUNS)} recorded runs. Report statistics are in {stats}.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument("--export-from", type=Path, metavar="RUNS_DIRECTORY")
    modes.add_argument("--out", type=Path, metavar="NEW_REPLAY_DIRECTORY")
    cli.add_argument("--tex", type=Path, help="Also copy the regenerated macros to this path")
    args = cli.parse_args()
    if args.export_from:
        export(args.export_from, args.archive)
        return
    replay(args.archive, args.out)
    if args.tex:
        shutil.copyfile(args.out / "final-results.tex", args.tex)


if __name__ == "__main__":
    main()
