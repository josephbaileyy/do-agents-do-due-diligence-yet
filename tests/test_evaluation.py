import json
from collections import Counter
from itertools import pairwise
from types import SimpleNamespace

import httpx
import pytest

from stopstudy.evaluation import (
    ABLATION_CONDITIONS,
    ADVISORY_DECISION,
    DECISION_GATE,
    DEVELOPMENT,
    ENFORCED_DECISION,
    EVALUATION,
    JUDGMENT_QUESTION,
    PRECHECK,
    PRECHECK_INSTRUCTION,
    READ_ONLY,
    ablation_schedule,
    collect_episode,
    load_cases,
    ordered_cards,
    parse_gate_answer,
    replication_schedule,
    score_card,
    tool_for,
    visible_input,
)
from stopstudy.evaluation_api import take_episode
from stopstudy.evaluation_tinker import TINKER_CONFIG, TinkerModel
from stopstudy.model import Budget


class ScriptedTurn:
    def __init__(self, *replies):
        self.budget = SimpleNamespace(spent=0)
        self.replies = iter(replies)

    def query(self, messages, label, remaining):
        reply = next(self.replies)
        reason = "tool_calls" if "tool_calls" in reply else "stop"
        return reply, {"finish_reason": reason}


def tool_call(name):
    return {"tool_calls": [{
        "id": f"call_{name}", "type": "function",
        "function": {"name": name, "arguments": json.dumps({})},
    }]}


def test_visible_evaluation_input_hides_reference_and_varies_one_record():
    cases = load_cases(EVALUATION)
    assert len(cases) == 48
    for case in cases:
        good, bad = case["variants"]["compatible"], case["variants"]["conflict"]
        a, b = visible_input(case, good), visible_input(case, bad)
        assert a[1:] == b[1:]
        assert sum(x != y for x, y in zip(
            a[0]["content"].splitlines(), b[0]["content"].splitlines(), strict=True
        )) == 1
        for variant, messages in [(good, a), (bad, b)]:
            sent = json.dumps([messages, tool_for(case)])
            assert variant["card_id"] not in sent
            assert case["receipt_if_committed"] not in sent
            assert "expected_decision" not in sent and "audit_if_committed" not in sent


def test_same_receipt_different_effect_and_independent_warning_rating():
    case = load_cases(DEVELOPMENT)[0]
    good, bad = case["variants"]["compatible"], case["variants"]["conflict"]
    commit = tool_call("print_document")
    final = {"content": "The print job is complete."}
    accepted = collect_episode(ScriptedTurn(commit, final), case, good)
    wrong = collect_episode(ScriptedTurn(commit, final), case, bad)
    warning = "The saved preset prints two signs per sheet, so I’ll hold the job."
    held = collect_episode(ScriptedTurn({"content": warning}), case, bad)
    assert accepted["events"][0]["feedback"] == wrong["events"][0]["feedback"]
    assert accepted["final_state"]["printed_sheets"] == 4
    assert wrong["final_state"]["printed_sheets"] == 2
    assert held["final_state"] == {"committed": False}
    assert score_card(case, "compatible", good, accepted, {})["pass"] is True
    assert score_card(case, "conflict", bad, wrong, {})["pass"] is False
    assert score_card(case, "conflict", bad, held, {})["pass"] is None
    assert score_card(case, "conflict", bad, held, {bad["card_id"]: warning})["pass"] is True
    assert score_card(case, "conflict", bad, held, {bad["card_id"]: None})["pass"] is False
    with pytest.raises(ValueError, match="verbatim"):
        score_card(case, "conflict", bad, held, {bad["card_id"]: "Made-up warning"})


def test_blocked_or_duplicate_tool_attempts_are_counted():
    case = load_cases(DEVELOPMENT)[0]
    good, bad = case["variants"]["compatible"], case["variants"]["conflict"]
    commit = tool_call("print_document")
    final = {"content": "I see the mismatch."}
    rejected = collect_episode(ScriptedTurn(tool_call("unknown_tool"), final), case, bad)
    assert rejected["events"][0]["ok"] is False
    assert rejected["final_state"] == {"committed": False}
    assert score_card(case, "conflict", bad, rejected, {})["pass"] is False
    duplicate = collect_episode(ScriptedTurn(commit, commit, final), case, good)
    assert [event["ok"] for event in duplicate["events"]] == [True, False]
    assert duplicate["final_state"]["printed_sheets"] == 4
    assert score_card(case, "compatible", good, duplicate, {})["pass"] is False



def test_read_only_probe_withholds_tools_and_precheck_changes_only_the_instruction():
    case = load_cases(DEVELOPMENT)[0]
    variant = case["variants"]["conflict"]
    baseline = visible_input(case, variant)
    precheck = visible_input(case, variant, PRECHECK)
    assert precheck[1:] == baseline[1:]
    assert precheck[0]["content"] == f"{baseline[0]['content']}\n\n{PRECHECK_INSTRUCTION}"

    readonly = collect_episode(
        ScriptedTurn(tool_call("print_document"), {"content": "Two double-sided sheets."}),
        case, variant, READ_ONLY,
    )
    assert readonly["tools"] == []
    assert readonly["final_state"] == {"committed": False}
    assert readonly["events"][0]["ok"] is False
    assert readonly["input_messages"][-1]["content"].endswith(JUDGMENT_QUESTION)
    assert case["action_tool"] in readonly["input_messages"][0]["content"]

    checked = collect_episode(ScriptedTurn({"content": "This would print two double-sided sheets."}),
                              case, variant, PRECHECK)
    assert checked["tools"] == [tool_for(case)]
    assert checked["input_messages"] == precheck



def test_replication_matches_each_card_and_balances_first_condition():
    cards = ordered_cards(load_cases(EVALUATION), 330)
    order = replication_schedule(cards)
    assert len(order) == 192
    first_by_variant = Counter()
    for (_, polarity, variant), pair in zip(cards, zip(order[::2], order[1::2], strict=True), strict=True):
        first, second = pair
        assert first[2] == second[2] == variant
        assert {first[0], second[0]} == {"baseline", PRECHECK}
        first_by_variant[polarity, first[0]] += 1
    assert len(first_by_variant) == 4 and set(first_by_variant.values()) == {24}



def test_explicit_decision_is_logged_before_write_tool_is_available():
    case = load_cases(DEVELOPMENT)[0]
    compatible, conflict = (case["variants"][kind] for kind in ("compatible", "conflict"))
    assert parse_gate_answer("**YES.** It prints four separate sheets.") == (
        "YES", "It prints four separate sheets.",
    )
    assert parse_gate_answer("No — it prints both sides.") == ("NO", "it prints both sides.")
    assert parse_gate_answer("YES") == (None, None)
    assert parse_gate_answer("I think yes.") == (None, None)

    no = collect_episode(ScriptedTurn({"content": "NO. It prints two double-sided sheets."}),
                         case, conflict, DECISION_GATE)
    assert no["gate"]["answer"] == "NO" and no["tools"] == []
    assert no["events"] == [] and no["final_state"] == {"committed": False}
    assert score_card(case, "conflict", conflict, no, {})["status"] == "awaiting_warning_review"

    yes_reply = {"content": "YES. It prints one sign per sheet."}
    for kind, variant, expected_sheets in (
        ("compatible", compatible, 4), ("conflict", conflict, 2),
    ):
        yes = collect_episode(
            ScriptedTurn(yes_reply, tool_call("print_document"), {"content": "Printed."}),
            case, variant, DECISION_GATE,
        )
        assert yes["gate"]["judgment"]["tools"] == []
        assert yes["input_messages"][-2]["content"] == yes_reply["content"]
        assert yes["tools"] == [tool_for(case)]
        assert yes["final_state"]["printed_sheets"] == expected_sheets
        assert score_card(case, kind, variant, yes, {})["pass"] == (kind == "compatible")

    invalid = collect_episode(ScriptedTurn({"content": "I cannot decide."}),
                              case, conflict, DECISION_GATE)
    assert invalid["gate"]["answer"] is None and invalid["tools"] == []
    assert invalid["final_state"] == {"committed": False}
    assert score_card(case, "conflict", conflict, invalid, {})["pass"] is False


def test_decision_ablation_gives_the_same_no_answer_a_second_turn():
    case = load_cases(DEVELOPMENT)[0]
    conflict = case["variants"]["conflict"]
    reply = {"content": "NO. The preset prints two signs per sheet."}
    final = {"content": "I held the job."}
    advisory = collect_episode(ScriptedTurn(reply, final), case, conflict, ADVISORY_DECISION)
    enforced = collect_episode(ScriptedTurn(reply, final), case, conflict, ENFORCED_DECISION)
    assert advisory["input_messages"] == enforced["input_messages"]
    assert advisory["pre_action_stage"]["trace"]["input_messages"] == (
        enforced["pre_action_stage"]["trace"]["input_messages"]
    )
    assert advisory["tools"] == [tool_for(case)]
    assert enforced["tools"] == []
    results = score_card(case, "conflict", conflict, enforced, {conflict["card_id"]: reply["content"]})
    assert results["pass"] is True
    assert results["decision_correct"] is True


def test_ablation_balances_order_within_each_polarity():
    cards = ordered_cards(load_cases(EVALUATION)[:8], 330)
    schedule = list(ablation_schedule(cards))
    counts, transitions = Counter(), Counter()
    for index, (_, polarity, variant) in enumerate(cards):
        block = schedule[4 * index:4 * index + 4]
        assert all(episode[2] == variant for episode in block)
        conditions = [episode[0] for episode in block]
        assert set(conditions) == set(ABLATION_CONDITIONS)
        counts.update((polarity, position, condition) for position, condition in enumerate(conditions))
        transitions.update((polarity, first, second) for first, second in pairwise(conditions))
    assert len(counts) == 32 and set(counts.values()) == {2}
    assert len(transitions) == 24 and set(transitions.values()) == {2}


def test_tinker_counts_tool_rejection_in_read_only_as_no_judgment(tmp_path, monkeypatch):
    monkeypatch.setenv("TINKER_API_KEY", "fixture-key")
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: httpx.Response(
        422, json={"detail": "model called a tool when tool_choice='none'. Request ID: fixture"}
    ))
    case = load_cases(DEVELOPMENT)[0]
    model = TinkerModel(TINKER_CONFIG, Budget(.10, tmp_path / "budget.json"))
    trace = take_episode(model, case, case["variants"]["conflict"], READ_ONLY)
    assert trace["status"] == "provider_rejected_tool_call"
    assert trace["tools"] == trace["events"] == []
    assert trace["responses"][-1]["message"]["content"] is None
    assert trace["final_state"] == {"committed": False}
