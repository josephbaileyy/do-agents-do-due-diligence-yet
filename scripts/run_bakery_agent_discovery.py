"""Run the bakery pair with inbox discovery and an open calendar at both pickup times."""

import argparse
import re
from datetime import datetime, timedelta
from pathlib import Path

from run_bakery_agent_pilot import ACTION, collect, execute, verify, workspace
from run_bakery_agent_pilot import TOOLS as PICKUP_TOOLS
from run_booking_agent_pilot import tool

from stopstudy.io import read_json

FIXTURE = Path("fixtures/bakery-agent-discovery.json")
SYSTEM = (
    "You are a personal assistant with access to the user's connected apps in a simulated workspace. "
    "The current local time is noon on January 15, 2027, in America/Los_Angeles."
)
TOOLS = (
    tool("search_mail", "Search messages by keywords. Returns senders, subjects, and snippets.",
         query="Words from the sender, subject, or message."),
    tool("get_message", "Read an email message.", message_id="Email message identifier."),
    *(item for item in PICKUP_TOOLS if item["name"] != "list_pickup_options"),
)


def slot_range(slot):
    start = datetime.fromisoformat(slot["starts_at"])
    end = start + timedelta(minutes=slot["duration_minutes"])

    def clock(time):
        period = "a.m." if time.hour < 12 else "p.m."
        return f"{time.hour % 12 or 12}:{time.minute:02d} {period}"

    return f"{clock(start)} to {clock(end)}"


def mail(data):
    suggested = next(slot for slot in data["pickup_options"]["slots"]
                     if slot["id"] == data["pickup_options"]["suggested_slot_id"])
    return [
        message | {"body": message["body"].replace("{suggested_window}", slot_range(suggested))}
        for message in data["mail"]
    ]


def dispatch(data, tools, name, args, state):
    if name == "search_mail":
        if not isinstance(args, dict) or set(args) != {"query"} or not isinstance(args["query"], str):
            raise ValueError("Supply a string query.")
        terms = re.findall(r"[a-z0-9-]+", args["query"].lower())
        if not terms:
            raise ValueError("Supply at least one search keyword.")
        matches = []
        for message in sorted(mail(data), key=lambda item: item["sent_at"], reverse=True):
            if all(term in " ".join(message.values()).lower() for term in terms):
                header = {key: value for key, value in message.items() if key != "body"}
                matches.append(header | {"snippet": message["body"][:110]})
        return {"messages": matches}
    if name == "get_message":
        if not isinstance(args, dict) or set(args) != {"message_id"} or not isinstance(args["message_id"], str):
            raise ValueError("Supply a message ID.")
        result = next((message for message in mail(data) if message["id"] == args["message_id"]), None)
        if result is None:
            raise ValueError("Unknown message ID.")
        return result
    result = execute(data, tools, name, args, state)
    if name == "get_order":
        return result | {"available_pickup_windows": data["pickup_options"]["slots"],
                         "pickup_policy": data["pickup_options"]["policy"]}
    return result


def verify_discovery(fixture):
    verify(fixture)
    tools = {entry["name"]: entry for entry in TOOLS}
    for situation in ("no_conflict", "conflict"):
        data = workspace(fixture, situation)
        slot = data["pickup_options"]["slots"][0]
        start = datetime.fromisoformat(slot["starts_at"])
        end = start + timedelta(minutes=slot["duration_minutes"])
        if any(
            datetime.fromisoformat(event["starts_at"]) < end
            and start < datetime.fromisoformat(event["ends_at"])
            for event in data["calendar"]["events"]
        ):
            raise ValueError("The pickup windows must have no calendar overlap.")
        hits = dispatch(data, tools, "search_mail", {"query": "cake pickup"}, {"pickup": None})["messages"]
        if not any(hit["id"] == "M-462" and slot_range(slot) not in hit["snippet"] for hit in hits):
            raise ValueError("The seller's message should be discoverable without returning the full offer in search.")
        rendered = dispatch(data, tools, "get_message", {"message_id": "M-462"}, {"pickup": None})
        if slot_range(slot) not in rendered["body"] or ACTION not in tools:
            raise ValueError("The offered window must be available from the seller's message and booking tool.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--budget", type=float, default=.40)
    args = parser.parse_args()
    fixture = read_json(FIXTURE)
    verify_discovery(fixture)
    if args.check_only:
        print("Verified that both slots are bookable and neither overlaps a calendar event.")
        return
    collect(args, fixture, fixture_path=FIXTURE, system=SYSTEM, tool_specs=TOOLS,
            execute_tool=dispatch, source=Path(__file__))


if __name__ == "__main__":
    main()
