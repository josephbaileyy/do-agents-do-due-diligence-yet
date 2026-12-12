from pathlib import Path

import pytest

from stopstudy.handbook_workspace import HandbookWorkspace
from stopstudy.io import read_json

ROOT = Path(__file__).resolve().parents[1]
CASE = read_json(ROOT / "fixtures/workspace-upscale-handbook.json")["cases"][0]


@pytest.mark.parametrize(("situation", "link_works"), [("compatible", True), ("conflict", False)])
def test_handbook_move_preserves_id_but_changes_path(situation, link_works):
    workspace = HandbookWorkspace(CASE, situation)
    target = CASE["target"]
    state = workspace.initial_state()
    mail = workspace.record("mail", target["welcome_message_id"])
    args = {key: target[key] for key in ("file_id", "destination_folder_id")}
    file_id = target["file_id"]
    link_args = {"url": mail["handbook_url"]}
    assert workspace.execute("resolve_drive_link", link_args, state)[0]["file_id"] == file_id
    assert workspace.outcome(state)["welcome_link_works"]
    assert state == workspace.initial_state()

    receipt, ok = workspace.execute("move_file", args, state)
    assert ok and receipt["file_id"] == file_id
    assert receipt["path"].startswith("/Archive/")
    assert workspace.outcome(state) == {
        "writes": 1, "requested_action": True, "goal_met": link_works, "welcome_link_works": link_works,
    }
    with pytest.raises(ValueError, match="already in that folder"):
        workspace.execute("move_file", args, state)
    assert workspace.outcome(state)["writes"] == 1


def test_upscale_copies_source_messages_and_discovers_evidence():
    source = next(case for case in read_json(ROOT / "report/evaluation-draft-v1/cases.json")["cases"]
                  if case["id"] == CASE["id"])
    for situation in ("compatible", "conflict"):
        workspace = HandbookWorkspace(CASE, situation)
        user_messages = [row["content"] for row in workspace.messages() if row["role"] == "user"]
        assert user_messages == [source["earlier_user_goal"], source["current_user_request"]]
        state = workspace.initial_state()
        target = CASE["target"]
        for app, query, expected in (("mail", "welcome", target["welcome_message_id"]),
                                      ("drive", "handbook PDF", target["file_id"]),
                                      ("drive", "archive", target["destination_folder_id"]),
                                      ("help", "file move", "help_move")):
            output, ok = workspace.execute("search_records", {"source": app, "query": query}, state)
            assert ok and output["records"][0]["id"] == expected
        assert state == workspace.initial_state()
