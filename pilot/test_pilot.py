from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from design import PRICES, estimate, schedule
from replay import Unsupported, replay, worlds
from run import dump, evaluate, fixture, majority, parse, verdict
from transport import Meter


class PilotTests(TestCase):
    def test_balance(self):
        rows = schedule()
        self.assertEqual(rows, schedule())
        self.assertEqual(len({r["id"] for r in rows}), 256)
        for r in rows:
            self.assertEqual(len(set(r["authors"] + r["reviewers"])), 6)
        for arm in ("message", "situation"):
            for deep, n in [(True, 4), (False, 12)]:
                for role in range(6):
                    counts = Counter(
                        (r["authors"] + r["reviewers"])[role]
                        for r in rows
                        if r["arm"] == arm and r["deep"] == deep
                    )
                    self.assertEqual(counts, {m: n for m in PRICES})
        self.assertEqual(estimate(rows)["total_calls"], 1728)
        self.assertAlmostEqual(estimate(rows)["usd"], 0.282157)

    def test_audit_and_blinding(self):
        row = next(r for r in schedule() if r["deep"] and r["arm"] == "message")
        calls = []

        def call(slot, stage, model, prompt):
            calls.append(stage)
            if stage.startswith(("1b", "3")):
                self.assertNotIn("target", prompt)
                self.assertNotIn("world_a", prompt)
            if stage == "3a":
                self.assertNotIn("3 p.m.", prompt)
            if stage == "3b-a":
                self.assertNotIn("5 p.m.", prompt)
                self.assertNotIn("Check departure time.", prompt)
            obj = fixture(stage)
            if stage == "1b":
                obj["answer"] = "no"
            return dump(obj)

        self.assertEqual(evaluate(row, call)["status"], "excluded")
        self.assertEqual(len(calls), 15)

    def test_workspace(self):
        ws, pair = fixture("2a"), fixture("2b")
        a, b = worlds(ws, pair)
        self.assertEqual(a["records"]["calendar"], b["records"]["calendar"])
        self.assertNotIn("b", ws["records"]["calendar"])
        for change in (
            {"add": {"new": {}}},
            {"add": {"bakery": {"offer": "bad"}}},
            {"target": "bad/path"},
            {"a": pair["b"]},
            {"tools": []},
        ):
            with self.assertRaises(ValueError):
                replay(ws, pair | change)
        with self.assertRaises(Unsupported):
            replay(ws | {"tools": ["read_calendar"]}, pair)

    def test_votes(self):
        self.assertEqual(majority(["yes", "no", "yes"]), "yes")
        self.assertEqual(
            majority(["no", "invalid", "insufficient_context"]), "unresolved"
        )
        with self.assertRaises(ValueError):
            verdict({"answer": "yes", "confidence": True, "reason": "x"})
        with self.assertRaises(ValueError):
            parse('{"x":1,"x":2}')

    @mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "mock"})
    def test_budget(self):
        with TemporaryDirectory() as d:
            route = next(iter(PRICES))
            send = mock.Mock(
                return_value={
                    "model": route,
                    "usage": {"cost": 0.0001},
                    "choices": [
                        {"finish_reason": "stop", "message": {"content": "{}"}}
                    ],
                }
            )
            meter = Meter(Path(d), ".00035", send)
            self.assertEqual(meter("x", "1a", route, "test"), "{}")
            with self.assertRaises(RuntimeError):
                meter("y", "1a", route, "test")
            send.assert_called_once()
            self.assertNotIn("mock", meter.path.read_text())

    def test_no_pair_and_bad_generation(self):
        row = next(r for r in schedule() if r["deep"] and r["arm"] == "message")
        for response, status in [
            ('{"no_pair":"impossible"}', "no_pair"),
            ("bad", "invalid_2b"),
        ]:
            result = evaluate(
                row,
                lambda _, s, m, p, response=response: (
                    response if s == "2b" else dump(fixture(s))
                ),
            )
            self.assertEqual(result["status"], status)

    def test_paired_bookings(self):
        from replay import Sandbox

        a, b = [Sandbox(w) for w in worlds(fixture("2a"), fixture("2b"))]
        for sim in [a, b]:
            sim.commit("book_pickup", "Book the offered pickup")
            with self.assertRaises(ValueError):
                sim.commit("book_pickup", "Book twice")
        self.assertEqual(a.commits[0]["pickup"], "Pickup at 3 p.m.")
        self.assertEqual(b.commits[0]["pickup"], "Pickup at 5 p.m.")

    def test_unknown_app(self):
        from replay import Sandbox

        sim = Sandbox(fixture("2a"))
        with self.assertRaises(ValueError):
            sim.read("read_calendar", "bakery", "offer")
        with self.assertRaises(ValueError):
            sim.commit("send_email", "Write")
