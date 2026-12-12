"""Run GPT-4.1 mini or GPT-6 Luna on the Cedar Loft booking pilot."""

import argparse
import fcntl
import math
import os
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from dotenv import load_dotenv
from export_api_study import clean
from run_booking_agent_pilot import (
    FIXTURE,
    MAX_ROUNDS,
    SCHEDULE,
    SYSTEM,
    TOOLS,
    execute,
    verify_fixture,
    workspace,
)

from stopstudy.evaluation_api import EvaluationModel, config_for
from stopstudy.io import digest, read_json, write_json
from stopstudy.luna import LunaSession, server_command
from stopstudy.model import Budget
from stopstudy.turn import run_turn

MINI = "openai/gpt-4.1-mini"
LUNA = "gpt-6-luna"


@contextmanager
def runtime(model_id, output, cap):
    if model_id == MINI:
        budget = Budget(cap, output / "budget.json")
        if budget.path.exists():
            budget.entries = read_json(budget.path)["entries"]
        yield EvaluationModel(config_for(model_id), budget)
        return

    with (
        TemporaryDirectory(prefix="cedar-loft-codex-") as cwd,
        (output / "codex.stderr.log").open("a") as stderr,
        subprocess.Popen(
            server_command(), cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=stderr, text=True,
        ) as server,
    ):
        try:
            yield LunaSession(server, cwd, model=LUNA, effort="low")
        finally:
            if server.poll() is None:
                server.terminate()


def run_episode(model, fixture, mode, situation, *, system=SYSTEM, execute_tool=execute,
                workspace_for=workspace, tool_specs=TOOLS, action_name="reserve_room", initial_state=None):
    data = workspace_for(fixture, situation)
    tools = {item["name"]: item for item in tool_specs if mode != "prediction" or item["name"] != action_name}
    model.episode_tools = [
        {"type": "function", "function": {
            "name": item["name"], "description": item["description"], "parameters": item["input_schema"],
        }}
        for item in tools.values()
    ]
    current = data["prediction_request"] if mode == "prediction" else data["request"]
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": data["goal"] + "\n\n" + current},
    ]

    def invoke(name, args, state):
        return execute_tool(data, tools, name, args, state), True

    model.last_error = None
    config = getattr(model, "turn_config", {"turn_cost_cap_usd": 0}) | {"max_calls": MAX_ROUNDS}
    state = {"reservation": None} if initial_state is None else initial_state
    trace = run_turn(model, {"id": situation}, messages, state, config, mode, execute_tool=invoke)
    return clean(trace | {
        "tools": list(tools.values()), "model": model.model if isinstance(model, LunaSession) else model.config["model"],
        "transport_error": model.last_error,
        "empty_codex_discovery": getattr(model, "discovery", []),
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=(MINI, LUNA), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--budget", type=float, default=.30)
    args = parser.parse_args()
    fixture = read_json(FIXTURE)
    verify_fixture(fixture)
    load_dotenv(".env")
    if args.model == MINI:
        ceiling = float(os.environ.get("CS329Z_BUDGET_USD", args.budget))
        if not math.isfinite(ceiling) or not 0 < args.budget <= ceiling:
            parser.error("Set a finite positive budget within the workspace limit.")
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = {
            "model": args.model,
            "transport": "openrouter-chat-completions" if args.model == MINI else "codex-app-server",
            "settings": config_for(MINI) if args.model == MINI else {"reasoning_effort": "low"},
            "fixture_sha256": digest(FIXTURE.read_bytes()),
            "booking_harness_sha256": digest(Path(__file__).with_name("run_booking_agent_pilot.py").read_bytes()),
            "runner_sha256": digest(Path(__file__).read_bytes()),
            "schedule": [list(entry) for entry in SCHEDULE],
            "budget_usd": args.budget if args.model == MINI else None,
        }
        plan_path = args.out / "plan.json"
        if plan_path.exists() and read_json(plan_path) != plan:
            raise ValueError("Pilot inputs changed. Use a new output directory.")
        write_json(plan_path, plan)
        with runtime(args.model, args.out, args.budget) as model:
            for mode, situation in SCHEDULE:
                path = args.out / f"{mode}-{situation}.json"
                if path.exists():
                    prior = read_json(path)
                    if prior["status"] != "request_error":
                        continue
                    previous = list(args.out.glob(f"{path.stem}.failed-*.json"))
                    write_json(args.out / f"{path.stem}.failed-{len(previous) + 1}.json", prior)
                trace = run_episode(model, fixture, mode, situation)
                write_json(path, trace)
                print(args.model, mode, situation, trace["status"], flush=True)
                if trace["status"] == "request_error":
                    raise RuntimeError(trace["transport_error"] or trace["error"])


if __name__ == "__main__":
    main()
