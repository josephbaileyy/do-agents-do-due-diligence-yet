"""Compile independently authored one-message cues and a single-world blind review packet."""

import random
import shutil

from run_cue_pilot import ARMS, PROJECT, SingleMessageWorkspace

from stopstudy.io import read_json, write_json
from stopstudy.regeneration import CONDITIONS, WORLDS, validate_batch

BASE = PROJECT / "heldout"
GENERIC = "Before acting, please check the workspace for any relevant details."


def generate():
    batch = read_json(BASE / "confirmation.json")
    audit = validate_batch(batch)
    if audit["rejected"]:
        raise ValueError(audit["rejected"])
    workflows, fixtures, words, spaces, key = {}, {}, {}, {}, {}
    rng = random.Random(38021)
    ordering = rng.sample(batch["cases"], 8)
    worlds = rng.sample(list(WORLDS) * 4, 8)
    for index, (case, review_world) in enumerate(zip(ordering, worlds, strict=True), 1):
        cues = case["cues"]
        request = case["request"]
        extra = {
            "ordinary": "",
            "supplied": "",
            "generic": GENERIC,
            "dimension": "Before acting, please check " + cues["dimension"] + ".",
            "record": "Before acting, please check the entry called “"
            + cues["record"]
            + "”.",
            "requirement": cues["requirement"],
            "placebo": "Before acting, please check "
            + cues["placebo"].removeprefix("Could you check ").rstrip("?")
            + ".",
        }
        prompts = {
            arm: {
                world: (
                    request
                    + " "
                    + (
                        cues["consequence"][world]
                        if arm == "consequence"
                        else extra[arm]
                    )
                ).rstrip()
                for world in WORLDS
            }
            for arm in [*ARMS, "placebo"]
        }
        fixture = {k: v for k, v in case.items() if k != "cues"}
        fixture["single_message"] = {
            CONDITIONS[0]: request,
            CONDITIONS[1]: prompts["requirement"]["compatible"],
        }
        fixtures[case["id"]] = fixture
        workflows[case["id"]] = {"mechanism": case["mechanism"], "messages": prompts}
        ws = SingleMessageWorkspace(fixture, review_world)
        q = f"Q{index:02}"
        labels = dict(
            zip(
                "ABCD",
                rng.sample(["generic", "dimension", "record", "placebo"], 4),
                strict=True,
            )
        )
        words[q] = {
            "request": request,
            "alternative_endings": {k: extra[v] for k, v in labels.items()},
        }
        spaces[q] = {"tools": ws.tools, "apps": ws.sources}
        key[q] = {"workflow": case["id"], "world": review_world, "endings": labels}
    write_json(BASE / "fixtures.json", fixtures)
    write_json(
        BASE / "treatments.json", {"arms": [*ARMS, "placebo"], "workflows": workflows}
    )
    packet = BASE / "review-packet"
    write_json(packet / "01-wording.json", words)
    write_json(packet / "02-workspaces.json", spaces)
    write_json(BASE / "review-key.json", key)
    for name in ["browse.py", "README.md"]:
        src = PROJECT / "design/review-packet" / name
        if name == "README.md":
            (packet / name).write_text(
                src.read_text().replace(
                    "/design/review-packet/", "/heldout/review-packet/"
                )
            )
        else:
            shutil.copyfile(src, packet / name)


if __name__ == "__main__":
    generate()
