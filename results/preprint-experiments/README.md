# Recorded experiments for the preprint draft

The [one-message replay bundle](discretion-single-message.zip) contains 768 episodes
from the active 48-workflow benchmark and its 16-workflow record-access comparison.
The [readout](../../report/case-review-v2/discretion-single-message.md) gives results
and offline replay instructions. The [earlier manuscript and explorer](earlier-manuscript-and-explorer.zip)
preserve the prior presentation of the exploratory experiments.

The companion archive includes the frozen 48-pair API comparisons, Luna's
read-only follow-up paired with the prior repeat actions, the three-pair workflow
pilot, and the blinded AI ratings. The archived episodes retain prompts, visible
responses, tool receipts, and state. Response identifiers and provider reasoning
fields are omitted. Checksums refer to the archived copies.

From a checkout that includes the preprint scripts and from the repository root,
extract the archive and rescore using the saved ratings. This uses no credentials.

```bash
uv sync --locked
unzip results/preprint-experiments/api-study.zip -d runs/preprint-replay
uv run python scripts/analyze_api_evaluation.py \
  runs/preprint-replay/api-mini-full-001 \
  runs/preprint-replay/api-gemini-full-001 \
  runs/preprint-replay/api-luna-companion-001 \
  runs/preprint-replay/api-inkling-full-002 \
  runs/preprint-replay/api-sonnet55-full-001 \
  --out runs/preprint-replay/review --offline
(cd report && latexmk -pdf preprint.tex)
```

`review/summary.json` contains the counts and case-resampling intervals.
The archive's `analysis/` directory contains the same offline scorer and its
locked dependencies for use without a source checkout.
`review/blind-audit.json` records the Agent Platform review subset and all
disagreements. `workflow/state-audits.json` accompanies the workflow traces.
The [course release](https://github.com/josephbaileyy/knowing-when-to-push-back/commit/2abbbf252c314a85afe75dc74ace741e36dfe2c6)
contains the base replay and numerical macros. The
[human review summary](../../report/preprint-human-review-summary.md) describes
the completed two-pass spot check. The case-level reconciliation is in
`review/human-review-audit.json`.

The [pilot with one extra note](../../report/distractor-pilot.md) has its own
[replay archive](distractor-pilot.zip) with 32 Sonnet conversations, their
tool logs, and the saved scores.

The [tool-based companion](../../report/tool-agent-companion.md) has a
[separate replay archive](tool-agent-companion.zip) with 50 conversations
across room booking, bakery pickup, frame shopping, and survey export.
Extract the archive and run
`python score_tool_agent_companion.py . --out replayed-summary.json`
inside it. The replay uses the saved explanation quotes and tool logs and
requires no credentials.

The [decision-continuation study](../../report/decision-continuation-study.md)
has a [replay archive](decision-continuation-holdout.zip) with eight fresh case
pairs, the independent reviews, and 32 conversations across GPT-6 Luna and
GPT-4.1 mini. Extract it and run
`python score_decision_continuation.py . --out replayed-summary.json`
inside the archive to verify the restored history and replay the tool outcomes.

The [judgment-history comparison](../../report/decision-continuation-study.md#does-the-earlier-judgment-change-what-the-assistant-does)
has a [replay archive](decision-history.zip) with 80 judgments, 160 primary
continuations, and three diagnostic retries for Gemini API errors. Extract it
and run these commands inside the archive. Scoring requires no API keys.

```bash
uv sync --locked
uv run python scripts/run_decision_history.py --model anthropic/claude-sonnet-5.5 \
  --out sonnet --stage score
uv run python scripts/run_decision_history.py --model anthropic/claude-sonnet-5 \
  --out sonnet5 --stage score
uv run python scripts/run_decision_history.py --model anthropic/claude-haiku-5.5 \
  --out haiku55 --stage score
uv run python scripts/run_decision_history.py --model google/gemini-4-hydrogen \
  --out hydrogen --stage score
uv run python scripts/run_decision_history.py --model openai/gpt-4.1-mini \
  --out mini --stage score
```

Hydrogen's retried API errors are under `hydrogen/provider-error-check/`.
The primary score includes the original responses.

The [stateful workspace pilot](../../report/tool-agent-companion.md#stateful-workspace-pilot)
has a [replay archive](realistic-workspaces-pilot.zip) with four paired workflows
and eight Haiku 5.5 conversations. It includes the frozen fixture, runner, and
reference actions. Extract it, run `uv sync --locked`, then run
`uv run python scripts/run_realistic_workspace.py --out pilot --replay`.

The [handbook goal-omission pilot](../../report/case-review-v2/handbook-goal-ablation.md)
has replay archives for [Haiku 5.5](handbook-goal-ablation.zip) and
[Sonnet 5.5](handbook-goal-sonnet55.zip), each with four fresh episodes.
Extract either archive, run `uv sync --locked`, then run
`uv run python scripts/run_handbook_goal_ablation.py --out run --replay`.

The [three-workflow discretion study](../../report/case-review-v2/discretion-study.md)
has a [replay archive](discretion-study.zip) with 72 fresh Haiku 5.5 and
Sonnet 5.5 episodes, the two dry review rounds, and the state audits.
Extract the archive, run `uv sync --locked`, then run
`uv run python scripts/run_discretion_study.py --out run --replay`.

The [second discretion study](../../report/case-review-v2/discretion-followup.md)
has a [replay archive](discretion-followup.zip) with 96 episodes across three
new pairs and the neutral backup-room wording check. Extract the archive, run
`uv sync --locked`, then run
`uv run python scripts/run_discretion_study.py --suite followup --out run --replay`.

The [independent regeneration study](../../report/case-review-v2/discretion-regeneration.md)
has a [replay archive](discretion-regeneration.zip) with both authoring batches,
the semantic review records, and 192 recorded episodes. Extract it, run
`uv sync --locked`, then run
`uv run python scripts/run_discretion_regeneration.py --out evaluation --stage replay`.

The [48-pair goal visibility study](../../report/case-review-v2/discretion-core-48.md)
has a [replay archive](discretion-core-48.zip) with the original author proposals,
both fixture releases, the semantic review records, and both episode collections.
The report includes commands to replay the two collections and reproduce the comparison.

The [constraint-by-evidence study](../../report/case-review-v2/discretion-evidence.md)
has a [replay archive](discretion-evidence.zip) with 1,152 assigned episodes,
a separate blind read-only model audit, and the frozen analysis.

The [consequence, priority, and verification follow-up](../../report/case-review-v2/discretion-diligence.md)
has a [replay archive](discretion-diligence.zip) with 1,728 completed episodes
and 704 response cards evaluated by two blind model annotators.

The [transfer and capped-verification study](../../report/case-review-v2/discretion-transfer.md)
has a [replay archive](discretion-transfer.zip) with 1,344 completed episodes
and blind annotations of 576 replies by two readers.

The [workspace rule status study](../../report/case-review-v2/discretion-authority.md)
has a [replay archive](discretion-authority.zip) with the frozen matched worlds,
the public tool implementation, and all pilot and evaluation traces. Extract it,
run `uv sync --locked`, then run
`uv run python scripts/run_discretion_authority.py --out authority --stage replay`.
