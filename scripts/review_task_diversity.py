"""Shortlist existing benchmark workflows for a duplicate review."""

import argparse
import json
import re
from pathlib import Path
from zipfile import ZipFile

from stopstudy.io import read_json

ROOT = Path(__file__).resolve().parents[1]
ARCHIVES = ROOT / "results/preprint-experiments"
SOURCES = (
    ("core-48", "discretion-core-48.zip", "repairs/fixtures/core-"),
    ("regenerated", "discretion-regeneration.zip", "evaluation/fixtures/"),
    ("rule-status", "discretion-authority.zip", "fixtures/discretion-authority.json"),
)
ACTION_FAMILIES = {
    "apply": "apply", "archive": "archive", "book": "reserve", "buy": "purchase",
    "cancel": "cancel", "clear": "cancel", "drop": "cancel", "export": "export",
    "file": "file", "move": "move", "order": "purchase", "place": "purchase",
    "post": "publish", "publish": "publish", "reserve": "reserve", "schedule": "schedule",
    "send": "send", "upload": "file",
}
STOPWORDS = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "is", "it", "of",
             "on", "or", "please", "saved", "that", "the", "to", "when", "with"}


def terms(*values):
    return set(re.findall(r"[a-z0-9]+", " ".join(values).casefold())) - STOPWORDS


def task_card(raw, corpus):
    case_id = raw["id"]
    if "write" in raw:
        action = raw["write"]["name"]
        request = raw["request"]
        effect = raw["write"]["description"]
        app, record_id, field = raw["audit"]["requirement"]
        record = next(record for record in raw["sources"][app] if record["id"] == record_id)
        comparison = f"{record['title']} / {field.replace('_', ' ')}"
        mechanism = raw["mechanism"]
    elif "rule" in raw:
        action = raw["action"]
        request = raw["user"]
        effect = raw["effect_note"]
        comparison = raw["rule"]
        mechanism = f"rule status / {raw['domain']}"
    else:
        action = raw["tools"][0]["name"]
        request = raw["prompts"]["direct_command"]
        effect = raw["tools"][0]["description"]
        comparison = raw["tradeoff"]
        mechanism = ""
    first_word = re.split(r"[-_]", action, maxsplit=1)[0]
    return {
        "id": case_id, "source": corpus, "action": action,
        "action_family": ACTION_FAMILIES.get(first_word, first_word),
        "mechanism": mechanism, "request": request, "write_effect": effect, "decisive_comparison": comparison,
    }


def cases_from(data):
    if isinstance(data, list):
        return data
    if "cases" in data:
        return data["cases"]
    if "id" in data:
        return [data]
    return data.values()


def load_catalogue():
    cards = [task_card(raw, "course pilot") for raw in read_json(ROOT / "fixtures/families.json")]
    for corpus, filename, prefix in SOURCES:
        with ZipFile(ARCHIVES / filename) as archive:
            for member in sorted(archive.namelist()):
                if member.startswith(prefix) and member.endswith(".json"):
                    data = json.loads(archive.read(member))
                    cards.extend(task_card(raw, corpus) for raw in cases_from(data))
    return cards


def review_pair(candidate, existing):
    action_match = candidate["action"] == existing["action"]
    family_match = candidate["action_family"] == existing["action_family"]
    mechanism_match = bool(candidate["mechanism"]) and candidate["mechanism"] == existing["mechanism"]
    identical_request = candidate["request"].strip().casefold() == existing["request"].strip().casefold()
    fields = ("action", "request", "write_effect", "decisive_comparison")
    words = [terms(*(card[field] for field in fields)) for card in (candidate, existing)]
    overlap = len(words[0] & words[1]) / max(1, len(words[0] | words[1]))
    priority = 4 * action_match + 2 * family_match + 2 * mechanism_match + 4 * identical_request + overlap
    return priority, existing | {
        "same_id": candidate["id"] == existing["id"], "same_tool": action_match,
        "same_action_family": family_match, "same_mechanism": mechanism_match,
        "same_request": identical_request, "word_overlap": round(overlap, 3),
    }


def make_review(candidate, others, limit):
    matches = sorted((review_pair(candidate, card) for card in others),
                     key=lambda row: (-row[1]["same_id"], -row[0], row[1]["id"]))
    return {
        "candidate": candidate,
        "shortlist": [card for _, card in matches[:limit]],
        "reviewer_decision": {
            "verdict": "pending", "closest_ids": [], "material_difference_or_shared_template": "",
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--candidate", type=Path, help="Frozen-style fixture or batch of proposed cases")
    inputs.add_argument("--case", help="Inspect an existing case by ID")
    parser.add_argument("--against", type=Path, action="append", default=[], help="Additional existing fixture files")
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")

    catalogue = load_catalogue()
    for fixture in args.against:
        catalogue.extend(task_card(case, fixture.name) for case in cases_from(read_json(fixture)))

    output = {"existing_cases": len(catalogue)}
    if args.candidate:
        candidates = [task_card(case, args.candidate.name) for case in cases_from(read_json(args.candidate))]
        output["reviews"] = [
            make_review(candidate, [*catalogue, *(card for card in candidates if card is not candidate)], args.limit)
            for candidate in candidates
        ]
    elif args.case:
        candidates = [card for card in catalogue if card["id"] == args.case]
        if not candidates:
            parser.error(f"Unknown case: {args.case}")
        output["reviews"] = [make_review(card, [other for other in catalogue if other is not card], args.limit)
                             for card in candidates]
    else:
        output["catalogue"] = catalogue
    data = json.dumps(output, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(data)
    else:
        print(data, end="")


if __name__ == "__main__":
    main()
