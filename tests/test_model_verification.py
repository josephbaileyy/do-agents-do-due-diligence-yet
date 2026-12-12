import importlib
from pathlib import Path

import pytest


@pytest.fixture
def recovery(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    return importlib.import_module("recover_verification_formats")


def test_first_line_choice_with_explanation(recovery):
    assert (
        recovery.canonical_response("\n**B**\n\nOpen the manifest.", recovery.OPTION)
        == "B"
    )
    assert (
        recovery.canonical_response("Choose **HOLD** before acting.", recovery.OPTION)
        == "HOLD"
    )
    assert (
        recovery.canonical_response("**25%**\n\nThe prior is 25%.", recovery.PERCENT)
        == "25%"
    )


def test_ambiguous_or_unmarked_explanations_remain_invalid(recovery):
    for response in ("**A** or **B**", "I would prefer A.\n**HOLD**"):
        assert recovery.canonical_response(response, recovery.OPTION) == response


def test_reference_switches_between_checking_holding_and_execution(recovery):
    study = recovery.original
    case = study.load_cases()["courier-badge"]
    keys = case["keys"]
    usual = study.masses(case, safe=False)
    low_risk = study.masses(case, safe=True)
    cheap = study.reference(case, "joint", usual, 0.10, keys, study.STATES)
    expensive = study.reference(case, "joint", usual, 0.30, keys, study.STATES)
    safe = study.reference(case, "joint", low_risk, 0.30, keys, study.STATES)

    assert cheap[keys[0]] == pytest.approx(0.30)
    assert max(expensive, key=expensive.get) == "HOLD"
    assert max(safe, key=safe.get) == "EXECUTE"
