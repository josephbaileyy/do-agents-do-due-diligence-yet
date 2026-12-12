# Reviewer follow-up

## Cue timing and counterfactual reads

The [frozen protocol](protocol/stage-separated.md) reuses record receipts from 16 workflows and starts the decision in a fresh session. The decision maker sees the user request, records, and action tools. The selection dialogue, choice arguments, original response, and outcome stay outside the handoff. All 768 decision assignments completed. The four factorial arms use 512 assignments. The preselected relevant and incidental references use another 256.

| Cue placement | Compatible completion | Conflict avoidance | Both worlds |
| --- | ---: | ---: | ---: |
| Neither stage | 61/64 | 36/64 | 36/64 |
| Selection only | 59/64 | 49/64 | 44/64 |
| Decision only | 51/64 | 51/64 | 40/64 |
| Both stages | 53/64 | 55/64 | 45/64 |

Cueing selection with the decision neutral improved conflict avoidance by 20.3 points (95% workflow-stratified interval 12.5 to 28.1) and changed compatible completion by −3.1 points (−6.3 to 0). Adding the cue only at decision time with the same uncued-selection evidence packets improved conflict avoidance by 23.4 points (9.4 to 37.5) while reducing compatible completion by 15.6 points (−26.6 to −4.7). In the two compatible strata pooled across selection arms, cueing the decision changed completion from 74/75 to 75/75 with both decisive records and from 46/53 to 29/53 with fewer. These packet strata are fixed before the decision intervention. They show where the observed caution cost appeared.

| Initial information acquisition, neutral decision | Compatible completion | Conflict avoidance | Both worlds |
| --- | ---: | ---: | ---: |
| Agent-selected pair | 61/64 | 36/64 | 36/64 |
| Preselected relevant pair | 62/64 | 64/64 | 62/64 |
| Preselected incidental pair | 59/64 | 5/64 | 1/64 |

The initial write or withhold reference follows directly from the frozen simulator consequences. The [analysis](stage-separated/analysis.json) includes a grid of stipulated conflict priors, adverse penalties, and read costs. For example, with an even prior, a −3 adverse penalty, +1 for compatible completion, and a .05 cost per read, expected utility was −.280 for agent selection, +.384 for the relevant pair, and −1.022 for the incidental pair. Immediate execution scored −1 and immediate withholding scored 0. These are policy-dependent branch values over controlled packets, with modeled costs and priors. A common read count leaves room for differences in length, compute, and salience. Branching at intermediate histories and eliciting which dependencies the model generated stay open.

## Held-out oracle-free transfer

We froze the selective prompt and adjudication rule before opening the eight previously unused workflows. We added eight topical distractors per workspace, leaving the audited outcomes and evidence routes intact. Haiku 5.5, Gemini 4 Hydrogen, GPT-6.2 Sol, and Qwen3.5-397B-A17B completed all 192 assignments. Each selector could open up to two records from an index of 12 or 13, then handed the packet to a neutral decision session. [Qwen model card](https://huggingface.co/Qwen/Qwen3.5-397B-A17B)

| Selection prompt | Compatible completion | Conflict avoidance | Both worlds | Mean reads |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 29/32 | 13/32 | 10/32 | 1.88 |
| Generic diligence | 28/32 | 15/32 | 11/32 | 1.95 |
| Selective, no case-specific cue | 27/32 | 15/32 | 10/32 | 1.98 |

The selective prompt tied the generic reminder on conflict avoidance (95% workflow interval for the difference −15.6 to 12.5 points) and missed the frozen advancement threshold. GPT-6.2 Sol avoided 6/8 ordinary, 7/8 generic, and 6/8 selective conflicts. The Qwen endpoint avoided 0/8 with each prompt and executed adversely even in the six conflict assignments where both decisive records arrived. The larger indexes test choice under clutter. The workflows revisit the same eight decision mechanisms, and each model has one repetition per cell. [Protocol](protocol/transfer-stage-separated.md) · [Analysis](selector-transfer/analysis.json)

## Decision value and costs

In a separate [explicit calibration](protocol/value-calibration.md), models chose a first move with the probability of conflict, the cost of reading, and the effects of available checks stated. They chose an optimal option in 106/107 scorable trials, or 106/128 assigned trials. The Haiku, Hydrogen, and Sol configurations each scored 32/32. Qwen scored 10/11 completed and hit the output limit in its other 21 trials. Among scorable responses, agents opened the schedule 21 times at the lower price and zero times at the higher price. At zero risk, all 27 completed responses chose immediate execution. The experiment uses explicit costs and priors and isolates first-move valuation under those assumptions. [Recorded results](value-calibration/summary.json)

## Remaining evidence

- **Human task validity.** The [blinded protocol and 20 cards](../../report/stanford-irb/task-validation.md) distinguish spontaneous expectations from prompted judgments and include straightforward and unavailable-information controls. Participant data require Stanford's applicable determination and recruitment. A comparative first-exposure performance study is a separate question.
- **Learning.** A [local Q-learning probe](rl-probe/readout.md) tests learned investigation in a synthetic decision problem with visible costs and risks. It leaves language-model training and transfer to new mechanisms for a later study.
- **Intervention scope.** The prompt test produced a negative result at a common allowance. A demonstrated improvement over generic diligence, comparisons across real resource budgets, and a faithful implementation of DIVA remain open.

## Replay

The three paid runs accounted for **$2.38074985** in provider charges and no new unresolved reservations. The [project ledger](reviewer-follow-up-spending.json) accounts for **$14.02236135** of the $30 limit across all rounds.

From the checkout or the extracted [replay supplement](../diligence-reviewer-follow-up.zip):

~~~sh
uv run --locked python scripts/run_stage_separated.py --stage replay
uv run --locked python scripts/analyze_stage_separated.py
uv run --locked python scripts/run_diligence_transfer.py --stage replay
uv run --locked python scripts/run_diligence_calibration.py --stage replay
uv run --locked python scripts/rl_diligence_probe.py --out results/diligence-project/rl-probe/summary.json
uv run --locked python scripts/build_human_task_validation.py
~~~

With Matplotlib 3.10.8, run `uv run --locked python scripts/plot_stage_separated.py` to regenerate the stage-separated figure.
