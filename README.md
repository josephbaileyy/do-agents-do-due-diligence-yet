# Do agents do due diligence yet?

Start with [the manuscript](paper/review.pdf) and [the two-page pipeline](paper/prompt-flow.pdf).
The [pilot plan](pilot/PILOT.md) and [prompt cards](pilot/PROMPTS.md) supply the routes, prices and literal model prompts. The study is still in development. No live pilot results exist.

## Offline verification

Use Python 3.11+ from this checkout. Each run writes to a new directory.

```sh
python3 -m unittest discover -s pilot
python3 pilot/run.py plan --out runs/plan
python3 pilot/run.py demo --out runs/example
python3 pilot/run.py import --responses runs/example/events.jsonl --out runs/check
cmp runs/example/results.json runs/check/results.json
```

The demo repeats the bakery fixture across all 256 requests to exercise scheduling, duplicate counts and all 1,728 call paths. It does not measure model quality. Seed 3292027 balances each role in both arms and the 64 preselected cases. Save plan.json with the run. Review events.jsonl for raw prompts and replies, results.json for dispositions and summary.json for arm totals.

## Before live inference

- Inspect simulator coverage on more domains. The record adapter checks one changed record, reachable reads and synthetic commits. It understands a limited set of tool names. Only the bakery fixture has a specific booking effect. General writes record the requested operation. Reviewers see the readable records for the full-information contrast. These checks cannot prove one semantic fact changed, exclude contradictions or validate arbitrary real-world effects. Treat passing cases as candidates. Review unsupported tools by arm before interpreting yield.
- Reprice and verify the routes. Obtain explicit spend approval first. The optional live mode requires an exported OPENROUTER_API_KEY and an explicit --approved-usd ceiling. Use a dedicated provider-side key limit. Reservations use an input byte estimate plus overhead and output limits. The client cannot guarantee final provider charges. On a transport error stop and reconcile ledger.jsonl before spending again. No automatic retries or fallback models.
- Before main evaluation, freeze the split policy and precision target. All pilot cases stay in development.

## Reproduction

Build both PDFs from paper/ with latexmk -pdf main.tex prompt-flow.tex and copy main.pdf to review.pdf. The paper figures use local assets.

The [archived research snapshot](https://github.com/josephbaileyy/do-agents-do-due-diligence-yet/tree/612232c26769b1c6baa1a276daa9f62ecc44f96a) preserves the course code, archived trials, earlier controls, analysis notes and environment lock. To reproduce Section 3 in a separate directory, run the following from this branch.

```sh
git worktree add --detach ../course-replay 612232c26769b1c6baa1a276daa9f62ecc44f96a
cd ../course-replay
uv run --locked python scripts/replay_course.py --all
uv run --locked python scripts/report_evidence.py
```

For Appendix B consult research/due-diligence/EVIDENCE.md in that snapshot. The separate grounded-action research branch and course submission remain untouched.
