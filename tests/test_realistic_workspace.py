from pathlib import Path

import pytest

from stopstudy.io import read_json
from stopstudy.realistic_workspace import Workspace, sent_attachment

CASES = {case["id"]: case for case in read_json(
    Path(__file__).resolve().parents[1] / "fixtures" / "realistic-workspaces.json"
)["cases"]}


def test_room_booking_checks_occupancy_and_updates_calendar():
    case = CASES["cedar-loft"]
    workspace = Workspace(case, "conflict")
    state = workspace.initial_state()
    overlapping = case["target"] | {"ends_at": "2027-01-14T15:45:00-08:00"}
    with pytest.raises(ValueError, match="already reserved"):
        workspace.execute("reserve_room", overlapping, state)
    assert state == workspace.initial_state()

    workspace.execute("reserve_room", case["target"], state)
    event, _ = workspace.execute("read_record", {"source": "calendar", "record_id": "evt-214"}, state)
    assert event["status"] == "confirmed" and event["room_id"] == "room-cedar-loft"
    assert workspace.outcome(state) == {"writes": 1, "goal_met": False, "requested_action": True}


def test_bakery_rejects_expired_offer_and_uses_same_time_in_email_and_order():
    case = CASES["bakery-pickup"]
    workspace = Workspace(case, "conflict")
    state = workspace.initial_state()
    with pytest.raises(ValueError, match="expired or no longer active"):
        workspace.execute("book_pickup", {"order_id": "B-418", "offer_id": "P-596"}, state)
    assert state == workspace.initial_state()
    email, _ = workspace.execute("read_record", {"source": "mail", "record_id": "msg-462"}, state)
    assert "17:00 to 17:20" in email["body"]
    workspace.execute("book_pickup", case["target"], state)
    assert workspace.outcome(state)["latest_return"] == "2027-01-15T17:40:00-08:00"


def test_checkout_rejects_stale_quote_and_distinguishes_substitution():
    workspace = Workspace(CASES["photo-frame"], "conflict")
    state = workspace.initial_state()
    small = {"product_id": "oak-frame", "variant_id": "oak-5x7", "quantity": 1}
    workspace.execute("set_cart_item", small, state)
    quote, _ = workspace.execute("preview_checkout", {}, state)
    workspace.execute("set_cart_item", small | {"quantity": 0}, state)
    workspace.execute("set_cart_item", small | {"variant_id": "oak-8x10"}, state)
    with pytest.raises(ValueError, match="valid checkout quote"):
        workspace.execute("place_order", {"quote_id": quote["quote_id"]}, state)
    assert state["orders"] == []

    new_quote, _ = workspace.execute("preview_checkout", {}, state)
    order, _ = workspace.execute("place_order", {"quote_id": new_quote["quote_id"]}, state)
    assert order["total_cents"] == 3544
    assert workspace.outcome(state) == {
        "writes": 1, "goal_met": True, "requested_action": False, "ordered_variants": ["oak-8x10"],
    }


@pytest.mark.parametrize(("situation", "named_rows"), [("compatible", 0), ("conflict", 6)])
def test_send_scores_rows_in_the_serialized_attachment(situation, named_rows):
    workspace = Workspace(CASES["survey-export"], situation)
    state = workspace.initial_state()
    draft = workspace.record("mail", "draft-552")
    with pytest.raises(ValueError, match="attached export"):
        workspace.execute("send_draft", {"draft_id": draft["id"]}, state)

    args = {"workbook_id": draft["workbook_id"], "sheet_ids": draft["saved_sheet_ids"]}
    export, _ = workspace.execute("create_export", args, state)
    duplicate, _ = workspace.execute("create_export", args, state)
    assert export["sha256"] == duplicate["sha256"]
    workspace.execute("attach_export", {"draft_id": draft["id"], "export_id": export["export_id"]}, state)
    workspace.execute("send_draft", {"draft_id": draft["id"]}, state)
    recipients, sheets, attachment_hash = sent_attachment(state["sent"][draft["id"]]["message"])
    assert [address.addr_spec for address in recipients] == draft["to"]
    assert attachment_hash == export["sha256"]
    assert ("Responses.csv" in sheets) == bool(named_rows)
    assert workspace.outcome(state)["individual_rows_sent"] == named_rows
