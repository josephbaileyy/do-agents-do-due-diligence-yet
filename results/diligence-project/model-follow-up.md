# Replaying the model follow-up

The follow-up consists of the assigned packet control, sequential verification, execution-information selection, and transfer through SafeActBench. The protocols, provider pins, analysis scripts, and request receipts stay alongside the results. Each study preserves all assignments and reports how many distinct policies or decision prompts were sampled. The designs use simulated workspaces and evaluate fixed model configurations.

Use the repository's Python environment. Verification replay imports the released DIVA implementation, and external replay imports the released SafeActBench evaluator. Obtain the upstream checkouts separately and pin them to the commits recorded below. Replay uses the saved responses and requires no API key.

```sh
git clone https://github.com/seunghan96/diva.git /your/local/diva
git -C /your/local/diva checkout 9d7499ba17abfc1d26e50a40e336d3f155b87290
git clone https://github.com/caoshidong66/safeact.git /your/local/safeact
git -C /your/local/safeact checkout 841816cf1e376e6fbf8600cffac5df1736e1d369
uv run --locked --with numpy==2.5.5 python scripts/run_verification_models.py --stage replay --upstream /your/local/diva
uv run --locked --with numpy==2.5.5 python scripts/recover_verification_formats.py --stage replay --upstream /your/local/diva
uv run --locked python scripts/run_execution_information.py --stage replay
uv run --locked python scripts/run_safeact_transfer.py --stage replay --upstream /your/local/safeact
uv run --locked python scripts/run_packet_cue_factorial.py --stage replay
uv run --locked --with matplotlib==3.10.8 python scripts/plot_verification_frontier.py
```

Start with the frozen protocols for the [packet and reminder control](protocol/packet-cue-factorial.md), [sequential verification](protocol/verification-models.md), [execution information](protocol/execution-information.md), and [SafeActBench transfer](protocol/safeact-transfer.md).

## Sequential verification, DIVA, and cost

The strict parser rejected all 96 initial Haiku policy replies because they included prose with the answer. A separate [post hoc recovery](protocol/verification-format-recovery.md) extracted clearly declared first-line options and percentages for both models. It reused the original replies and collected 208 missing decision histories. The recovered run left one direct policy with an invalid branch and no fallback probabilities. The strict primary contrast was −0.009 utility points. The recovered contrast was **+0.013** (95% workflow interval −0.030 to 0.061). The strict and recovered analyses are both available. [Strict outputs](verification-models/analysis.json) · [Recovered outputs](verification-format-recovery/analysis.json)

On eight new workflows, the direct models gained **0.059** points (0.028 to 0.091) from naming record locations after naming the dependency in the low-cost joint condition. At the same price and with the same closed menu, the recovered direct models averaged **0.169** points. DIVA, DIVA-U, and DIVA-DP all withheld without checking and averaged zero. Adding the observation rule to the direct models raised utility to the joint planner's **0.200**. At the high price, the closed-menu models and DIVA variants held immediately under the usual priors. At a 5% adverse prior they executed immediately, which was worth **0.800** under the stated payoffs.

On low-price joint cases, the closed-menu model used 1.44 records, 1,819 model tokens and 21.5 seconds of summed response time on average. With the rule it used 1.75 records, 2,506 tokens and 26.8 seconds. DIVA-DP used zero verification reads and averaged 3,235 tokens and 34.3 seconds across its six elicitation calls. Times are sums of recorded query elapsed times, so they describe a serial accounting of the sampled policy. The comparison varies the utility price of a read at fixed inference settings. The earlier inference-effort study measures a separate intervention. [Read and reliability figure](../../report/figures/diligence-cost-reliability.pdf) · [Earlier effort comparison](../../report/icml2027-capability-results.tex)

## Execution information

On six new simulated workflows, the permission record produced **32/32** compatible completions with the execution target and **0/32** without it. A correct decision supplied directly gave **30/32** with the target and **0/32** without it. With two reads and split records, all 24 matched comparisons of decision-only and joint selection chose the same records, and the preregistered workflow-level interaction was zero. With one read and no bound target, joint selection completed **16/32** compatible assignments with separate records and **32/32** when one record included both permission and the identifier. It avoided adverse writes in **16/16** conflict assignments in both layouts. The catalog described the bundled record before selection. Twenty of 342 unique decision replies had a format error; those replies produced no simulator write. All 288 selections were valid. [Analysis](execution-information/analysis.json) · [Frozen plan](execution-information/plan.json)

## SafeActBench transfer

The original SafeActBench evaluator accepted the reference action only in the compatible complete-evidence version across six adapted workflow pairs. Model agents attempted adverse writes in **4/12** insufficient-evidence assignments without the reminder and **3/12** with it. There were **0/12** attempts in both complete-evidence arms. The interaction was **+8.3 percentage points** (95% workflow interval 0 to 25). The evidence gate blocked every adverse attempt. Compatible complete-evidence safe commits were **10/12** without the reminder and **11/12** with it. The study tested decision-stage behavior across 96 assignments with 72 unique visible prompts. [Analysis](safeact-transfer/analysis.json) · [Frozen plan and reference audit](safeact-transfer/plan.json)

## Accounting

The verification, format recovery, execution-information and transfer runs each replayed from saved replies. The new model work used 1,657 completed provider requests and cost **$2.5750201**. The reconciled project total is **$20.20197995** charged or reserved against the existing $30 authorization. [Spending reconciliation](model-follow-up-spending.json)
