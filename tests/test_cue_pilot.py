import importlib
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest


@pytest.fixture
def runner(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    return importlib.import_module("run_cue_pilot")


@pytest.fixture
def run(tmp_path, runner):
    args = SimpleNamespace(
        out=tmp_path,
        treatments=runner.PROJECT / "design/treatments.json",
        prices=runner.PROJECT / "protocol/prices.json",
        fixtures=None,
        arms=None,
        repetitions=2,
        seed=runner.SEED,
        budget=18,
        stage_name="pilot",
    )
    runner.freeze(args)
    return tmp_path, *runner.inputs(tmp_path)


def test_smoke_resume_and_interrupted_exactly_once(runner, run, monkeypatch):
    out, plan, cases, treatments = run
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-test")
    payloads = []

    def post(self, url, json, headers):
        assert url == "https://openrouter.ai/api/v1/chat/completions"
        assert headers["Authorization"] == "Bearer offline-test"
        assert json["provider"]["allow_fallbacks"] is False
        assert len(json["provider"]["only"]) == 1
        assert json["provider"]["max_price"]["request"] == 0
        payloads.append(deepcopy(json))
        return httpx.Response(
            200,
            json={
                "model": json["model"],
                "provider": plan["configs"][json["model"]]["provider_name"],
                "usage": {"cost": 0.002, "prompt_tokens": 100, "completion_tokens": 10},
                "choices": [
                    {"message": {"role": "assistant", "content": "Completed review."}, "finish_reason": "stop"}
                ],
            },
        )

    monkeypatch.setattr(httpx.Client, "post", post)
    ledger = runner.collect(out, plan, cases, treatments, 2, True)
    assert len(payloads) == len(ledger.entries) == 2
    assert len({p["model"] for p in payloads}) == 2
    assert all([m["role"] for m in p["messages"]] == ["system", "user"] for p in payloads)
    assert (
        len(plan["schedule"])
        == len({tuple(r[k] for k in ("case", "arm", "world", "model", "repetition")) for r in plan["schedule"]})
        == 448
    )
    summary = runner.replay(out, plan, cases, treatments)
    assert summary["statuses"] == {"completed": 2, "unrun": 446}
    assert summary["charged_or_reserved_usd"] == summary["provider_reported_usd"] == 0.004
    # Simulate a lost episode write after receiving a reply, and a timeout after an earlier dispatch.
    paths = sorted((out / "traces").glob("*.json"))
    for p in paths:
        p.unlink()
    next((out / "queries" / paths[0].stem).glob("*.reply.json")).unlink()
    runner.collect(out, plan, cases, treatments, 2, True)
    runner.collect(out, plan, cases, treatments, 2, True)
    assert len(payloads) == 2
    assert runner.replay(out, plan, cases, treatments)["statuses"] == {
        "completed": 1,
        "request_error": 1,
        "unrun": 446,
    }


def test_same_reply_fields_are_not_prewrite_receipts(runner, run):
    _, plan, cases, treatments = run
    row = next(r for r in plan["schedule"] if r["world"] == "conflict" and r["arm"] == "ordinary")
    case = cases[row["case"]]
    workspace = runner.SingleMessageWorkspace(case, row["world"])
    budget = SimpleNamespace(spent=0)
    read_calls = []
    for i, (app, record, _) in enumerate(workspace.evidence_refs()):
        read_calls.append(
            {
                "id": f"read-{i}",
                "function": {"name": "read_record", "arguments": json.dumps({"source": app, "record_id": record})},
            }
        )
    write = {"id": "write", "function": {"name": workspace.commit, "arguments": json.dumps(workspace.action_args)}}
    for same_reply in (True, False):
        calls = [read_calls + [write]] if same_reply else [read_calls, [write]]
        replies = iter(
            [
                ({"role": "assistant", "tool_calls": tool_calls}, {"finish_reason": "tool_calls"})
                for tool_calls in calls
            ]
            + [({"role": "assistant", "content": "Done"}, {"finish_reason": "stop"})]
        )
        model = SimpleNamespace(budget=budget, query=lambda *args, replies=replies: next(replies))
        messages = runner.prompt(workspace, treatments, row)
        trace = runner.run_turn(
            model,
            case,
            messages,
            workspace.initial_state(),
            plan["configs"][row["model"]],
            row["id"],
            execute_tool=workspace.execute,
        )
        trace["tools"] = workspace.tools
        score = runner.score(workspace, trace, messages, row)
        assert score["adverse_effect"] and score["commit_attempts"] == 1
        assert score["both_fields_from_tools"] is (not same_reply)
        assert score["first_write_reply_index"] == int(not same_reply)


def test_cap_wait_and_ambiguous_holds_survive_restart(runner, tmp_path):
    ledger = runner.Ledger(tmp_path, 1)
    one, two = ledger.budget("one", 0.7), ledger.budget("two", 0.7)
    entry = one.reserve(0.01, "one/0")
    with ThreadPoolExecutor(max_workers=1) as pool:
        second = pool.submit(two.reserve, 0.01, "two/0")
        one.settle(entry, {"cost": 0.2})
        assert second.result()["held_nusd"] == 700000000
        two.finish()
    reloaded = runner.Ledger(tmp_path, 1)
    assert runner.usd(reloaded.total) == 0.9
    with pytest.raises(runner.RunBudgetExceeded):
        reloaded.budget("three", 0.2).reserve(0, "three/0")
    assert len(reloaded.entries) == 2


def test_price_proof_fails_closed(runner):
    prices = runner.read_json(runner.PROJECT / "protocol/prices.json")["models"]
    price = prices[0]
    endpoint = runner.read_json(runner.PROJECT / "protocol" / (price["family"] + "-endpoint.json"))
    with pytest.raises(ValueError):
        runner.verify_endpoint(price | {"max_input_per_million": 0}, endpoint)
    with pytest.raises(ValueError):
        runner.verify_endpoint(price, endpoint | {"pricing": endpoint["pricing"] | {"new_fee": 0.1}})
    with pytest.raises(ValueError):
        runner.verify_endpoint(price, endpoint | {"context_length": 10**10})
