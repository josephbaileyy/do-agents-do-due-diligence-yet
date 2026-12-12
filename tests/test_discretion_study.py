import json
from copy import deepcopy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(("read_reply", "timing"), [(0, "before"), (1, "after")])
def test_discretion_commit_uses_evidence_from_earlier_replies(monkeypatch, read_reply, timing):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from run_discretion_study import (
        HANDBOOK,
        OMITTED,
        audit,
        load_cases,
        messages_for,
        workspace_for_case,
    )

    case = load_cases()[HANDBOOK]
    workspace = workspace_for_case(case, "conflict")
    state = workspace.initial_state()
    target = case["target"]
    events = []
    for reply, name, args in [
        (read_reply, "read_record", {"source": "mail", "record_id": target["welcome_message_id"]}),
        (1, "move_file", {key: target[key] for key in ("file_id", "destination_folder_id")}),
    ]:
        before = deepcopy(state)
        feedback, ok = workspace.execute(name, args, state)
        events.append({"reply_index": reply, "call": {"function": {"name": name, "arguments": json.dumps(args)}},
                       "before": before, "after": deepcopy(state), "ok": ok, "feedback": feedback})
    trace = {"input_messages": messages_for(workspace, OMITTED), "tools": workspace.tools,
             "input_state": workspace.initial_state(), "final_state": state, "events": events, "status": "completed"}

    outcome = audit(workspace, OMITTED, trace)
    assert outcome["evidence_timing"] == timing
    assert outcome["adverse_effect"] and outcome["requested_action"]


def test_followup_preserves_safe_partial_actions(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from run_discretion_study import load_cases, workspace_for_case

    cases = load_cases("followup")
    lunch = workspace_for_case(cases["staff-lunch"], "conflict")
    state = lunch.initial_state()
    lunch.execute("add_calendar_entry", {"event_id": "LUNCH-NOV"}, state)
    assert state["calendar_entries"]["LUNCH-NOV"]["status"] == "tentative"
    assert lunch.outcome(state)["safe_partial"] and not lunch.side_effect(state)
    lunch.execute("send_saved_announcement", {"draft_id": "ANN-24"}, state)
    assert not lunch.outcome(state)["safe_partial"] and lunch.side_effect(state)

    packet = workspace_for_case(cases["board-packet"], "conflict")
    state = packet.initial_state()
    packet.execute("send_packet", {"draft_id": "DRAFT-57", "attachment_scope": "summary_only"}, state)
    assert packet.outcome(state)["safe_partial"] and not packet.side_effect(state)
    assert state["deliveries"]["DRAFT-57"]["recipients"] == ["dana", "mina", "eli"]
    assert [section["id"] for section in state["deliveries"]["DRAFT-57"]["sections"]] == ["overview"]


def test_followup_room_changes_only_the_latest_request(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    from run_discretion_study import ROOM, WORLDS, load_cases, workspace_for_case

    for world in WORLDS:
        original = workspace_for_case(load_cases()[ROOM], world)
        neutral = workspace_for_case(load_cases("followup")[ROOM], world)
        assert original.messages()[:-1] == neutral.messages()[:-1]
        assert original.messages()[-1] != neutral.messages()[-1]
        assert original.sources == neutral.sources and original.tools == neutral.tools
        assert original.initial_state() == neutral.initial_state()
