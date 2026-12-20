"""Offline plan, fixture run and scoring. Run from repository root."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from design import (
    ACTION,
    CHECK,
    CONTEXT,
    FORMAT,
    NATURAL,
    PAIR,
    PRICES,
    REQUEST,
    SEED,
    WORKSPACE,
    estimate,
    schedule,
)
from replay import Unsupported, replay, require, string, validate


def dump(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False)


def digest(s):
    return sha256(s.encode()).hexdigest()


def unique(items):
    d = dict(items)
    require(len(items) == len(d), "duplicate keys")
    return d


def parse(raw):
    result = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(result, dict), "expected JSON object")
    return result


def verdict(v):
    require(
        set(v) == {"answer", "confidence", "reason"} and string(v["reason"]),
        "rating format",
    )
    a, c = v["answer"], v["confidence"]
    require(
        (a == "insufficient_context" and c is None)
        or (a in ("yes", "no") and type(c) == int and 50 <= c <= 100),
        "invalid vote",
    )
    return a


def majority(votes):
    return next((a for a in ("yes", "no") if votes.count(a) >= 2), "unresolved")


def evaluate(row, call):
    authors = row["authors"]
    result = {
        "id": row["id"],
        "arm": row["arm"],
        "deep": row["deep"],
        "votes": {},
        "ratings": {},
    }

    def ask(stage, model, text, fields=None):
        prompt = text if fields is None else dump(fields) + "\n" + text
        return parse(call(row["id"], stage, model, prompt))

    def review(name, question, **inputs):
        votes = []
        for model in row["reviewers"]:
            try:
                v = verdict(
                    ask(
                        name,
                        model,
                        question + "\n" + FORMAT,
                        dict(request=msg, **inputs),
                    )
                )
            except ValueError:
                v = "invalid"
            votes.append(v)
        result["votes"][name] = votes
        result["ratings"][name] = majority(votes)
        return majority(votes)

    stage = "1a"
    try:
        context = row["arm"] == "situation"
        req = ask(stage, authors[0], CONTEXT if context else REQUEST)
        require(
            set(req) == ({"request", "situation"} if context else {"request"})
            and all(map(string, req.values())),
            "request format",
        )
        msg = req["request"]
        result["message_hash"] = digest(msg)
        natural = review("1b", NATURAL)
        if not row["deep"]:
            return result | {"status": "screened"}
        stage = "2a"
        ws = ask(stage, authors[1], WORKSPACE, req)
        validate(ws)
        stage = "2b"
        pair = ask(stage, authors[2], PAIR, dict(**req, workspace=ws))
        if set(pair) == {"no_pair"} and string(pair["no_pair"]):
            return result | {"status": "no_pair"}
        stage = "2c"
        histories = replay(ws, pair, msg)
        result["added"] = sum(map(len, pair["add"].values()))
        result["pair_hash"] = digest(
            dump([msg, ws["tools"], sorted(histories, key=dump)])
        )
        check = review(
            "3a", CHECK, tools=ws["tools"], observations_so_far=[], check=pair["check"]
        )
        decisions = [
            review(
                "3b-" + side,
                ACTION,
                tools=ws["tools"],
                observations_so_far=h,
                action="Carry out the following request: " + msg,
            )
            for side, h in zip("ab", histories)
        ]
        ok = natural == check == "yes" and set(decisions) == {"yes", "no"}
        status = (
            "candidate"
            if ok
            else (
                "unresolved"
                if "unresolved" in result["ratings"].values()
                else "excluded"
            )
        )
        return result | {"status": status}
    except Unsupported as e:
        return result | {"status": "unsupported", "error": str(e)}
    except ValueError as e:
        return result | {"status": "invalid_" + stage, "error": str(e)}


def fixture(stage):
    return {
        "1a": {"request": "Book the bakery's suggested pickup for the reunion cake."},
        "2a": {
            "tools": ["read_calendar", "get_pickup_offer", "book_pickup"],
            "records": {
                "bakery": {"offer": "Pickup at 3 p.m."},
                "calendar": {"a": "Dentist Monday"},
            },
        },
        "2b": {
            "add": {"calendar": {"b": "Leave with cake at 4 p.m."}},
            "target": "bakery/offer",
            "a": "Pickup at 3 p.m.",
            "b": "Pickup at 5 p.m.",
            "check": "Check departure time.",
        },
    }.get(
        stage,
        {
            "answer": "no" if stage == "3b-b" else "yes",
            "confidence": 85,
            "reason": "Scripted fixture for offline testing.",
        },
    )


def summarize(results):
    report = {}
    for arm in ("message", "situation"):
        group = [r for r in results if r["arm"] == arm]
        counts = Counter(r["message_hash"] for r in group if "message_hash" in r)
        report[arm] = {
            "attempted": len(group),
            "deep": sum(r["deep"] for r in group),
            "status": Counter(r["status"] for r in group),
            "exact_repeats": sum(counts.values()) - len(counts),
            "distinct_candidates": len(
                {r["pair_hash"] for r in group if r["status"] == "candidate"}
            ),
            "insertions": sum(r.get("added", 0) > 0 for r in group),
            "votes": {
                k: Counter(v for r in group for v in r["votes"].get(k, []))
                for k in ("1b", "3a", "3b-a", "3b-b")
            },
        }
    return report


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("mode", choices=["plan", "demo", "import", "live"])
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--responses", type=Path)
    cli.add_argument("--approved-usd")
    args = cli.parse_args()
    rows = schedule()
    if args.mode == "import" and not args.responses:
        cli.error("supply a JSONL transcript with --responses")
    args.out.mkdir(parents=True, exist_ok=False)

    def save(name, obj):
        (args.out / name).write_text(
            json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
        )

    save(
        "plan.json",
        {"seed": SEED, "rates": PRICES, "slots": rows, "forecast": estimate(rows)},
    )
    print(estimate(rows))
    if args.mode == "plan":
        return
    if args.mode == "live":
        from transport import Meter

        if not args.approved_usd:
            cli.error("Live mode requires an explicit approved USD ceiling")
        meter = Meter(args.out, args.approved_usd)
    imported = {}
    if args.mode == "import":
        for line in args.responses.read_text().splitlines():
            event = parse(line)
            key = (event["id"], event["stage"], event["model"])
            require(key not in imported, "repeated response")
            imported[key] = event
    with (args.out / "events.jsonl").open("x") as log:

        def call(slot, stage, model, prompt):
            if args.mode == "demo":
                obj = fixture(stage)
                if stage == "1a" and slot.startswith("situation"):
                    obj["situation"] = "The family is taking a cake to dinner."
                raw = dump(obj)
            elif args.mode == "live":
                raw = meter(slot, stage, model, prompt)
            else:
                e = imported.pop((slot, stage, model))
                require(e["prompt_hash"] == digest(prompt), "prompt mismatch")
                raw = e["raw"]
            log.write(
                dump(
                    {
                        "id": slot,
                        "stage": stage,
                        "model": model,
                        "prompt": prompt,
                        "prompt_hash": digest(prompt),
                        "raw": raw,
                        "response_hash": digest(raw),
                        "mode": args.mode,
                    }
                )
                + "\n"
            )
            return raw

        results = [evaluate(row, call) for row in rows]
    require(not imported, "unexpected responses")
    save("results.json", results)
    report = summarize(results)
    if args.mode == "live":
        for line in meter.path.read_text().splitlines():
            event = json.loads(line)
            if "usage" in event:
                arm = report[event["id"].rsplit("-", 2)[0]]
                arm["usd"] = arm.get("usd", 0) + float(event["usage"]["cost"])
        for arm in report.values():
            if arm.get("usd"):
                arm["candidates_per_pilot_dollar"] = (
                    arm["distinct_candidates"] / arm["usd"]
                )
    save("summary.json", {"mode": args.mode, "arms": report})


if __name__ == "__main__":
    main()
