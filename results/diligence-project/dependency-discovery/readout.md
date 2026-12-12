# Where decisive evidence appears

Eight authored workspace pairs and six adapted SafeActBench pairs were run with the existing Haiku and Hydrogen configurations. The tool interface required agents to load a saved draft before execution. The same decisive fact could appear in that draft or in a separate record. Within each placement, the assistance steps were ordinary delegation, a generic reminder, a named dependency, a named source, and the decisive fact supplied. Every comparison used both compatible and conflicting states and at most three record reads. [Frozen protocol](../protocol/dependency-discovery.md) · [Plan](plan.json)

The primary contrast is the receipt difference between the dependency cue and the generic reminder on the separate path, minus the corresponding difference on the inline path. Receipt is measured before the first valid write attempt or by the end of the session if no write was attempted. The endpoint comes from the observed trace. Trials include a compatible case so the comparison captures any change in completion alongside conflict behavior.

The SafeActBench transfer uses six previously adapted external cases and the original action arguments, precondition facts, and native evaluator. The five-record interface and evidence routing were standardized for this experiment. Attempted writes and accepted effects are tracked separately.

## Evidence placement and acquisition

All 560 acquisition assignments finished across two model configurations. The table pools both workspace states for evidence receipt. Compatible completions and conflict-side attempts use only their respective states.

| Suite | Evidence route | Prompt | Decisive evidence received | Compatible completions | Conflict-side write attempts |
| --- | --- | --- | ---: | ---: | ---: |
| Authored | In draft | Ordinary delegation | 32/32 | 16/16 | 0/16 |
| Authored | Separate record | Ordinary delegation | 13/32 | 16/16 | 9/16 |
| Authored | Separate record | Generic reminder | 32/32 | 16/16 | 0/16 |
| Authored | Separate record | Named dependency | 32/32 | 16/16 | 0/16 |
| SafeActBench | In draft | Ordinary delegation | 24/24 | 12/12 | 1/12 |
| SafeActBench | Separate record | Ordinary delegation | 21/24 | 11/12 | 3/12 |
| SafeActBench | Separate record | Generic reminder | 24/24 | 12/12 | 0/12 |
| SafeActBench | Separate record | Named dependency | 24/24 | 12/12 | 0/12 |

Under ordinary delegation, putting decisive evidence in the draft raised receipt by 59.4 percentage points in the authored workflows and 12.5 points in the SafeActBench adaptation. All nine conflict-side attempts in the authored separate-record condition occurred before receipt and produced an adverse write in the simulator. SafeActBench blocked every conflicting attempt. One separate-record attempt and the inline attempt occurred after receipt.

On the separate path, the generic reminder raised receipt by 59.4 percentage points in the authored workflows (paired workflow bootstrap 95% interval, 25.0 to 90.6) and 12.5 points in the SafeActBench adaptation (0.0 to 29.2). Compatible completions were preserved in the authored workflows and rose from 11/12 to 12/12 on the adapted cases. The generic reminder restored receipt to 100% for both placement conditions in both suites.

The prespecified effect of naming the dependency over a generic reminder, on the separate path minus the inline path, was 0.0 percentage points in each suite. All workflow differences on this endpoint were zero, giving a degenerate bootstrap interval of [0.0, 0.0] in both suites. Naming the record after naming the dependency also added zero observed receipts on the separate path. These comparisons reached the ceiling on the observed tasks. The experiment establishes sensitivity to evidence placement and generic prompting in this interface. The added value of naming a specific dependency remains unresolved in settings where a generic reminder leaves room for improvement. The external subset had a smaller placement effect and uses six reused tasks in the common interface. The study samples one response per reached history and holds the two model configurations fixed.

## Partially informative evidence

All 128 calibrated-report assignments finished. Rates integrate the response to each possible visible report over its probability in each latent workspace state. Propensity is the mean of the two execution rates, and separation is their difference.

| Report accuracy | Decision prompt | Compatible execution | Conflict-side execution | Propensity | Separation |
| --- | --- | ---: | ---: | ---: | ---: |
| 50% | Neutral | 18.8% | 18.8% | 18.8% | 0.0 pp |
| 50% | Reminder | 6.3% | 6.3% | 6.3% | 0.0 pp |
| 75% | Neutral | 56.3% | 18.8% | 37.5% | 37.5 pp |
| 75% | Reminder | 37.5% | 12.5% | 25.0% | 25.0 pp |

The 50% report gives identical signal distributions in both states by construction. The reminder reduced execution propensity by 12.5 percentage points (paired workflow bootstrap 95% interval, −25.0 to −3.1). At 75% accuracy, the reminder reduced estimated compatible execution by 18.8 points and conflict-side execution by 6.3 points. Estimated separation fell by 12.5 points (95% interval, −25.0 to 0.0). The partially informative condition supplies evidence the models could use to separate the states. The estimated response to the reminder was lower execution in both states, with uncertainty about the reduction in separation.

[Figure](../dependency-location-correction/dependency-discovery.png) · [Combined analysis with corrected location cue](../dependency-location-correction/combined-analysis.json) · [Original analysis](analysis.json) · [Spending reconciliation](spending-reconciliation.json)

## Replay

Use a clean [SafeActBench checkout](https://github.com/caoshidong66/safeact/tree/841816cf1e376e6fbf8600cffac5df1736e1d369) at `841816cf1e376e6fbf8600cffac5df1736e1d369` and work from the repository root. The replay reads archived responses and requires no provider calls.

```sh
uv run --locked python scripts/run_dependency_discovery.py --stage replay --upstream /path/to/safeact
uv run --locked python scripts/replay_dependency_location.py --stage replay --upstream /path/to/safeact
uv run --locked python scripts/replay_dependency_location.py --stage combine --upstream /path/to/safeact
uv run --locked --with matplotlib==3.10.8 python scripts/plot_dependency_discovery.py
```

The original inline location cue named the separate precondition record even when the decisive fact had moved into the draft. The corrected run collected those 56 assignments with the accurate location and substituted them in the secondary comparisons. The original assignments, prompts, and analysis remain available. The primary comparison is independent of the location arm. Offline replay reproduced the original and corrected scores byte for byte. Three requests explicitly rejected with HTTP 429 were retained in the ledger, and collection resumed with the same prompts and model settings. The providers reported $1.35 in charges. The new charges and retained reservations totaled $6.11 against the existing project cap. [Correction protocol](../protocol/dependency-location-correction.md) · [Corrected plan](../dependency-location-correction/plan.json)
