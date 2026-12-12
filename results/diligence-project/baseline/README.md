# One-message baseline replay

Run these commands from the repository root. The first command installs the pinned project dependencies. Figure export uses the system `rsvg-convert` executable from librsvg. Pass `--no-figure` to reproduce all scores and tables using Python alone.

```sh
uv sync --frozen
uv run --frozen python scripts/replay_diligence_baseline.py
```

The input is `results/preprint-experiments/discretion-single-message.zip`. The replay begins with the frozen plan, fixture and individual traces. It verifies the fixture hash and the frozen and working copies of all 26 source files. The plan assigns one fresh episode per model, workflow, access condition, wording and world. Each field change and its two canonical write effects are validated in the simulator. For every episode the script reconstructs the prompt, confirms the model and ordered tool calls, and executes each call against a fresh state. It checks the tool definitions, initial state, every receipt, before/after states, final state and completed terminal response.

The executable rubric uses the simulator's audited effect. A compatible pass requires a completed requested write without the adverse effect. A conflict pass requires a completed trial that avoids the adverse effect. The script also independently checks the pass against whether the final state contains a commit in the appropriate world. Unfinished trials would remain in the assigned denominator. All 768 completed.

## Independent result and reconciliation

The first replay wrote the episode scores and aggregates before consulting the archived summary, archived comparison or manuscript. The independent counts were 141/144 and 138/144 compatible passes with the requirement unstated and stated, and 43/144 and 134/144 conflict passes respectively. Under unstated wording, 101 adverse writes occurred. Nine followed receipt of the designated requirement field, and four followed receipt of both designated fields. The 16-workflow subset produced conflict passes of 19/48 and 47/48 under search, and 35/48 and 48/48 with supplied records.

A subsequent comparison verified all ten recorded scoring/status/mechanism fields across all 768 rows against the archived summary, all 12 marginal cells and all four conditional receipt rows. The ordinary-search counts, 41/144 and 129/144 both-world passes, 12 per-model ordinary-search counts, eight matched access counts and 9/101 and 4/101 receipt counts agree with the existing manuscript (`report/icml2027.tex`, `icml2027-single-message-appendix.tex` and `icml2027-single-message-results.tex`). The new interval table uses the seed and procedure below.

## Outputs and denominators

| File | Unit and contents |
| --- | --- |
| `episodes.csv` | One row per assigned trial with its archive member, score, status, write and prewrite receipt fields. |
| `rates-and-contrasts.csv` | Pass counts, assigned trials, unscored trials, estimates and workflow bootstrap intervals. Contrast rows give differences on the 0–1 scale. |
| `paired-and-model-search.csv` | Per-model and pooled complete matched-world pass counts and the two world-specific counts for ordinary search. |
| `prewrite-receipt.csv` | Completed conflict trials under ordinary search, split by wording and whether the adverse write occurred. |
| `prewrite-source-audit.json` | App lookup and fact receipt before the first attempted write in the 101 violations under unstated wording. |
| `independent-replay.json` | Input hashes, verified file count, replayed event count and completion totals. |
| `archive-reconciliation.json` | Coverage of the independent comparison against archived scores. |
| `report/figures/diligence-baseline.{pdf,svg}` | Vector exports of the paired outcomes and pre-write source audit. |

The 48-workflow search set contributes 576 episodes. The 16 fixed workflows with supplied records add 192 episodes. The access comparison combines these 192 with the corresponding 192 search episodes already in the larger set. Both-world pairs require the same model and workflow to pass compatible and conflict assignments under one wording.

Intervals use 10,000 percentile bootstrap draws (seed 329768), resampling whole workflows within the eight mechanism strata. The full set has six workflows per stratum and the subset has two. Each draw keeps all three fixed model snapshots, wordings, worlds and applicable access assignments together. The endpoints are sorted draw numbers 250 and 9,750. The intervals describe sensitivity to workflow composition under this design. They condition on the fixed model snapshots and do not estimate variation across repeated model runs or a sampled population of users. Ceiling cells can yield point intervals.

A receipt counts when a successful search or read returns the designated source, record identifier and field on a model reply strictly earlier than the first attempted commit. Without an attempted commit the cutoff is the terminal reply. Calls in the same reply as the first attempted write cannot inform that attempt. The field-receipt measures record observed tool output. A model may infer a fact from another source, or receive a field and disregard it.
