"""Generate an independent JSON candidate batch from the frozen author recipe."""

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv
from run_realistic_workspace import SONNET

from stopstudy.evaluation_api import EvaluationModel, config_for
from stopstudy.io import digest, read_json, write_json
from stopstudy.model import Budget

ROOT = Path(__file__).resolve().parents[1]
RECIPE = ROOT / "fixtures/regeneration-author-recipe.txt"


def parse_cases(response):
    value = response.strip()
    if value.startswith("```"):
        value = value.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    recipe = RECIPE.read_text()
    budget = Budget(.25, args.out / "budget.json")
    if budget.path.exists():
        budget.entries = read_json(budget.path)["entries"]
    plan = {"recipe_sha256": digest(RECIPE.read_bytes()), "model": SONNET, "max_output_tokens": 10000}
    raw = args.out / "response.json"
    if raw.exists():
        prior = read_json(raw)
        if prior["plan"] != plan:
            raise ValueError("The recipe or author settings changed. Use a new output directory.")
        content = prior["text"]
    else:
        config = config_for(SONNET) | {"max_output_tokens": plan["max_output_tokens"]}
        model = EvaluationModel(config, budget)
        model.episode_tools = []
        response, meta = model.query([{"role": "user", "content": recipe}], "independent-author", budget.limit)
        content = response.get("content") or ""
        write_json(raw, {"plan": plan, "text": content, "status": meta["finish_reason"]})
    batch = parse_cases(content)
    write_json(args.out / "candidates.json", batch)
    print("Generated", len(batch["cases"]), "candidates.")


if __name__ == "__main__":
    main()
