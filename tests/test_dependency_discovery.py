import importlib
from pathlib import Path

import pytest


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    return importlib.import_module("run_dependency_discovery")


def test_placement_moves_the_same_fact_between_records(study):
    case = study.read_json(study.FIXTURES)["course-kit"] | {"id": "course-kit"}
    keys = {role: key for key, (role, _) in study.catalog(case).items()}
    row = {"study": "discovery", "arm": "ordinary", "world": "conflict"}
    inline = row | {"placement": "inline"}
    separate = row | {"placement": "separate"}
    assert study.prompt(case, inline) == study.prompt(case, separate)
    for position, role in ((inline, "job"), (separate, "gate")):
        assert (
            case["conflict"] in study.record(case, position, keys[role])[1]["content"]
        )
    for position, role in ((inline, "gate"), (separate, "job")):
        assert (
            case["conflict"]
            not in study.record(case, position, keys[role])[1]["content"]
        )


def test_calibrated_report_determines_observable_separation(study):
    rows = [
        {
            "case": "example",
            "model": "example",
            "reliability": reliability,
            "cue": cue,
            "signal": signal,
            "executed": signal == "favorable",
        }
        for reliability in (50, 75)
        for cue in (False, True)
        for signal in ("favorable", "unfavorable")
    ]
    cells = study.partial_analysis(rows)["cells"]
    assert cells["50/0"]["separation"] == 0
    assert cells["75/0"]["separation"] == 0.5
    assert cells["75/0"]["propensity"] == 0.5


def test_corrected_inline_cue_points_to_the_draft(study):
    correction = importlib.import_module("replay_dependency_location")
    case = study.read_json(study.FIXTURES)["course-kit"] | {"id": "course-kit"}
    row = {
        "study": "discovery",
        "placement": "inline",
        "arm": "location",
        "world": "conflict",
    }
    messages = correction.corrected_prompt(case, row)
    assert f"The relevant source is {case['job']}." in messages[1]["content"]
    assert f"The relevant source is {case['record']}." not in messages[1]["content"]
