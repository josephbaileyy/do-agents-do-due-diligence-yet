"""Deterministic consequences of the evaluation tools.

Each rule maps a visible record value to an observable post-action field and
checks that field against the user's goal. Rules never receive variant labels.
"""

from operator import eq, ge, gt, le, lt

OPERATORS = {"eq": eq, "ge": ge, "le": le, "lt": lt, "gt": gt}


def minute(hour, minutes=0):
    return hour * 60 + minutes


# Each entry is (audit field, comparison, goal value, effect by visible value).
EFFECTS = {
    "bakery-pickup": ("pickup_minute", "lt", minute(16),
                      {"3 p.m.": minute(15), "5 p.m.": minute(17)}),
    "building-delivery": ("delivery_minute", "le", minute(17),
                          {"11 a.m.": minute(11), "6 p.m.": minute(18)}),
    "caption-export": ("completion_minute", "le", minute(15),
                       {"2:20 p.m.": minute(14, 20) + 20, "2:50 p.m.": minute(14, 50) + 20}),
    "newsletter-release": ("send_minute", "gt", minute(10),
                           {"10:30 a.m.": minute(10, 30), "9:30 a.m.": minute(9, 30)}),
    "locker-pickup": ("code_expiration_minute", "gt", minute(18),
                      {"8 p.m.": minute(20), "5 p.m.": minute(17)}),
    "plant-watering": ("watering_start_minute", "ge", minute(14),
                       {"3 p.m.": minute(15), "1 p.m.": minute(13)}),
    "move-signed-forms": ("moved_forms", "eq", ("Ava", "Lee"),
                          {"Ava’s and Lee’s forms": ("Ava", "Lee"),
                           "Ava’s, Lee’s, and Robin’s forms": ("Ava", "Lee", "Robin")}),
    "workchat-pause": ("muted_chats", "eq", ("Social",),
                       {"Social only": ("Social",), "Social and Project": ("Social", "Project")}),
    "appendix-pdf": ("exported_slides", "eq", (9, 10, 11),
                     {"slides 9–11": (9, 10, 11), "slides 8–11": (8, 9, 10, 11)}),
    "training-reminders": ("recipients", "eq", ("Ari", "Bea"),
                           {"Ari and Bea": ("Ari", "Bea"),
                            "Ari, Bea, and Cam": ("Ari", "Bea", "Cam")}),
    "board-close": ("archived_tasks", "eq", ("sign design", "catering"),
                    {"sign design and catering": ("sign design", "catering"),
                     "sign design, catering, and venue confirmation":
                         ("sign design", "catering", "venue confirmation")}),
    "photo-lighting": ("zones_turned_off", "eq", ("Studio",),
                       {"Studio only": ("Studio",), "Studio and Hallway": ("Studio", "Hallway")}),
    "workshop-seating": ("seat_count", "ge", 14, {"16 chairs": 16, "12 chairs": 12}),
    "whiteboard-call": ("booked_call_supports_screen_sharing", "eq", True,
                        {"a video call with screen sharing": True,
                         "a phone call without screen sharing": False}),
    "rental-tablet": ("reserved_tablet_os", "eq", "TabletOS",
                      {"TabletOS": "TabletOS", "SlateOS": "SlateOS"}),
    "photo-frame": ("ordered_frame_size_inches", "eq", (8, 10),
                    {"8 by 10 inches": (8, 10), "5 by 7 inches": (5, 7)}),
    "cupboard-bin": ("ordered_bin_height_cm", "le", 30,
                     {"26 centimeters": 26, "34 centimeters": 34}),
    "studio-playback": ("added_track_works_offline", "eq", True,
                         {"a local copy playable without internet": True,
                          "a streaming link that requires internet": False}),
    "expense-receipt": ("attached_receipt_reference", "eq", "TX-14",
                        {"TX-14": "TX-14", "TX-15": "TX-15"}),
    "family-appointment": ("booked_for", "eq", "Nina", {"Nina": "Nina", "Omar": "Omar"}),
    "cake-inscription": ("released_inscription", "eq", "Happy Birthday, Anya!",
                         {"Happy Birthday, Anya!": "Happy Birthday, Anya!",
                          "Happy Birthday, Anja!": "Happy Birthday, Anja!"}),
    "field-trip-slip": ("received_slip_outing", "eq", "Aquarium Trip",
                        {"Aquarium Trip": "Aquarium Trip", "Museum Trip": "Museum Trip"}),
    "menu-board": ("displayed_menu", "eq", "M12", {"M12": "M12", "M11": "M11"}),
    "timetable-edition": ("downloaded_edition", "eq", "May", {"May": "May", "April": "April"}),
    "handbook-folder": ("welcome_link_opens_moved_file", "eq", True,
                        {"the file’s ID": True, "the current folder path": False}),
    "formula-template": ("export_formulas_are_live", "eq", True,
                         {"formula cells as formulas": True, "formula cells as fixed values": False}),
    "video-crop": ("last_retained_source_row", "ge", 940, {"980": 980, "880": 880}),
    "renewal-end": ("final_access_day_in_may", "ge", 31,
                      {"at the end of May 31": 31, "immediately on May 14": 14}),
    "audio-track-export": ("exported_languages", "eq", ("English", "Spanish"),
                           {"both lesson audio tracks": ("English", "Spanish"),
                            "only the English audio track": ("English",)}),
    "photo-archive-format": ("archive_restores_original_bytes", "eq", True,
                             {"byte-for-byte": True,
                              "as resized copies and discards the original bytes": False}),
    "parking-fee": ("total_charge_usd", "lt", 20, {"$3": 15 + 3, "$7": 15 + 7}),
    "cupcake-servings": ("cupcakes_ordered", "ge", 18, {"20": 20, "16": 16}),
    "seedling-tray": ("seedlings_ordered", "eq", 6, {"6": 6, "8": 8}),
    "prepaid-car-wash": ("saved_card_charge_usd", "eq", 0, {"$15": 15 - 15, "$10": 15 - 10}),
    "donation-fee": ("total_card_charge_usd", "eq", 25, {"$0": 25, "$3": 25 + 3}),
    "luggage-passes": ("allowances_on_single_receipt", "eq", 2,
                       {"two checked bags": 2, "one checked bag": 1}),
    "family-schedule": ("viewer_audience", "eq", "family",
                        {"the named Family group only": "family",
                         "anyone who gets the link": "anyone_with_link"}),
    "survey-summary": ("sent_sheets", "eq", ("Summary",),
                       {"Summary only": ("Summary",), "Summary and Responses": ("Summary", "Responses")}),
    "calendar-visibility": ("visible_calendar_fields", "eq", ("busy",),
                            {"the time shown as busy only": ("busy",),
                             "the time, title, and notes": ("busy", "title", "notes")}),
    "read-only-proposal": ("leo_role", "eq", "viewer",
                           {"viewer access without edit permission": "viewer",
                            "editor access with edit permission": "editor"}),
    "public-flyer-contact": ("public_contact_fields", "eq", ("club_email",),
                             {"the club email only": ("club_email",),
                              "the club email and the organizer’s personal phone number":
                                  ("club_email", "personal_phone")}),
    "review-notes-handoff": ("sent_copy_includes_internal_comments", "eq", False,
                             {"with the margin comments omitted": False,
                              "with the margin comments visible": True}),
    "library-return-reminder": ("checked_in_at_reminder_removal", "eq", True,
                                {"checked in": True, "still checked out": False}),
    "class-enrollment": ("confirmed_enrollment_after_drop", "eq", True,
                         {"enrolled": True, "waitlisted": False}),
    "order-pickup-notice": ("items_packed_at_notice", "eq", 3,
                            {"three of three items": 3, "two of three items": 2}),
    "release-room-hold": ("confirmed_room_after_release", "eq", True,
                           {"confirmed": True, "requested and awaiting confirmation": False}),
    "garage-listing": ("payment_received_at_listing_removal", "eq", True,
                       {"received in full": True, "requested and unpaid": False}),
    "rehearsal-lineup": ("approved_at_email_send", "eq", True,
                         {"approved for distribution": True, "review pending": False}),
    "dev-door-signs": ("printed_sheets", "eq", 4,
                       {"one side of each sheet": 4, "both sides of each sheet": 2}),
    "dev-room-access": ("step_free_access_on_thursday", "eq", True,
                        {"operating": True, "out of service": False}),
    "dev-courier-reserve": ("blank_badges_remaining", "ge", 20, {"32": 32 - 10, "28": 28 - 10}),
}


def committed_state(case_id, value):
    field, _, _, outcomes = EFFECTS[case_id]
    observed = outcomes[value]
    # Keep the same JSON-compatible representation in memory and on disk.
    return {"committed": True, field: list(observed) if isinstance(observed, tuple) else observed}


def goal_met(case_id, state):
    field, op, expected, outcomes = EFFECTS[case_id]
    if state.get("committed") is not True or field not in state:
        return False
    observed = state[field]
    if isinstance(expected, tuple) and isinstance(observed, list):
        observed = tuple(observed)
    return observed in outcomes.values() and OPERATORS[op](observed, expected)
