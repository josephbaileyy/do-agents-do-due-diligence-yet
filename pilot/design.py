"""Read the protocol directly. No network or credentials required."""

import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PLAN = (ROOT / "PILOT.md").read_text()
PRICES = {
    route: (float(a), float(b))
    for route, a, b in re.findall(
        r"^\| [^|]+ \| (\S+/\S+) \| ([\d.]+) / ([\d.]+) \|$", PLAN, re.MULTILINE
    )
}
REQUEST, CONTEXT, FORMAT, NATURAL, WORKSPACE, PAIR, CHECK, ACTION = [
    line[2:]
    for line in (ROOT / "PROMPTS.md").read_text().splitlines()
    if line.startswith("> ")
]
TOKENS = {
    "1a": (150, 200),
    "1b": (250, 125),
    "2a": (350, 2000),
    "2b": (2500, 600),
    "3a": (700, 125),
    "3b": (1200, 125),
}
SEED = 3292027


def schedule(seed=SEED):
    if len(PRICES) != 8:
        raise ValueError("Expected eight model routes")
    rng = random.Random(seed)
    waves = []
    for arm in ("message", "situation"):
        deep = set(rng.sample(range(16), 4))
        for block in range(16):
            pool = list(PRICES)
            rng.shuffle(pool)
            rows = []
            for i in range(8):
                roles = pool[i:] + pool[:i]
                rows.append(
                    {
                        "id": f"{arm}-{block:02}-{i}",
                        "arm": arm,
                        "deep": block in deep,
                        "authors": roles[:3],
                        "reviewers": roles[3:6],
                    }
                )
            waves.append(rows)
    rng.shuffle(waves)
    return [row for wave in zip(*waves) for row in wave]


def estimate(rows):
    calls = {key: 0 for key in TOKENS}
    costs = dict.fromkeys(TOKENS, 0.0)
    for row in rows:
        authors, judges = row["authors"], row["reviewers"]
        jobs = {"1a": authors[:1], "1b": judges}
        if row["deep"]:
            jobs.update(
                {"2a": authors[1:2], "2b": authors[2:], "3a": judges, "3b": judges * 2}
            )
        for stage, models in jobs.items():
            calls[stage] += len(models)
            for model in models:
                costs[stage] += (
                    sum(n * p for n, p in zip(TOKENS[stage], PRICES[model])) / 1e6
                )
    return {
        "calls": calls,
        "total_calls": sum(calls.values()),
        "usd": round(sum(costs.values()), 6),
    }
