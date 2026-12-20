# Costed development pilot · proposal only

No calls authorized. No findings yet. Keep development families out of the final sample. Costs below are planning assumptions, not live balances.

## Reuse

All pilot material and derivatives stay in development. Freeze the broader family exclusion rule before the main collection. See Appendix C of [the manuscript](../paper/review.pdf).

## Which generation procedure is worth scaling?

Generate one request per call, with or without a situation. Use the two literal prompts in [PROMPTS.md](PROMPTS.md). Proposed allocation preserves 256 requests and 64 deep reviews. Eight generators each make 16 calls per arm. Interleave fresh calls and count failures without replacement.

## Workspace construction

Use reusable application-specific operations backed by a shared record simulator. This reflects documented [Google Workspace tools](https://developers.google.com/workspace/guides/mcp-server-tools) and [OpenAI plugin guidance](https://developers.openai.com/plugins/plan/tools). We have no population estimate for how often assistants encounter this interface. At 2a freeze the tools before selecting the consequential fact. At 2c flag names or descriptions that reveal the intended check, and distinguish automatically returned evidence from voluntary investigation. Report unsupported bindings separately.

Follow steps 2a–2c in PROMPTS.md. Budget for up to 64 workspace calls plus 64 pair calls before reviews. Save the original workspace, additions and pair edits. Report pairs proposed per workspace attempted and the share of proposed and validated pairs using insertions separately. Count additions from the actual diff. Insertion use does not establish necessity. Record malformed responses, no_pair, contradictions and simulator limitations separately.

## Shared generation and review pool

| Family | Candidate route | Input / output USD per million tokens |
| --- | --- | ---: |
| OpenAI | openai/gpt-6-luna | 0.10 / 0.50 |
| Google | google/gemini-3.1-flash-lite | 0.25 / 1.50 |
| Anthropic | anthropic/claude-haiku-5.5 | 0.10 / 0.50 |
| Meta | meta/muse-ember-1.1 | 0.07 / 0.35 |
| Z.ai | z-ai/glm-5.3-flash | 0.042 / 0.184 |
| Qwen | qwen/qwen4-35b-a3b | 0.02 / 0.15 |
| DeepSeek | deepseek/deepseek-v4.1-flash-1214 | 0.034 / 0.60 |
| Mistral | mistralai/mistral-5-flash | 0.084 / 0.24 |

December 21 OpenRouter headline rates. Verify actual routes, token accounting and budget caps before launch. Check direct Gemini and Tinker access, quotas and model equivalence before relying on them. A route change can change behavior. Keep it fixed within model, and never silently substitute a checkpoint. No key limits or balances belong in public artifacts.

Use the newest comparable general-purpose text checkpoint in the same cost tier where available. Prefer stable model IDs over rolling aliases. Model capability on these tasks remains unverified. Inspect first-pass JSON validity, pair yield, disagreement and billed tokens by role and family. Keep failures in denominators. No silent replacements.

## What to measure

Screen every slot for format, naturalness, duplication, token use and cost. Before collection, draw four calls per generator and arm for full review (64 total). Failures count against yield. On preselected slots attempt all applicable reviews even after a negative answer. Distinguish inapplicable questions from negative ratings. For two otherwise interchangeable gates, compare cost per rejection on the same incoming cases, including repairs. Freeze the production order before scaling. Preassign three distinct families to 1a, 2a and 2b, and three others to the reviewer panel. Use the same panel at 1b, 3a and 3b in fresh, isolated calls. Balance within each arm and the deep subset. One feasible schedule shuffles the eight families per block and rotates the resulting list through eight positions. Assign the first three to author roles and the next three to review. Randomly preselect four of sixteen blocks per arm before collection. Freeze the seed. Collect all three independent votes for every applicable question, even if the first two agree. Require two matching yes or no votes. Keep unresolved cases separate and preserve all original ratings. Do not select tasks based on agent failures.

Use multiple generators to reduce dependence on any one generator's defaults. Report descriptive counts of distinct families, overlap and redundancy using the audit already needed for splitting. Include denominators by source and distinguish raw from validated proposals. Do not infer training-corpus diversity or a causal benefit of mixing models. Defer matched mixture comparisons unless they would change the scale-up decision.

Compare valid pairs per dollar after collapsing exact copies. Report raw counts, review disagreement, leakage and setup time. Include every slot in early-stage rates. Estimate later yield only on the random subsample and report denominators. Compare situation conditions within each generator. Treat small differences as unresolved, favoring simpler generation. No downstream agent evaluation or claim of optimality. If instability could change the decision, extend the uncertain cells on fresh proposals first.

## Evaluation target · provisional

Aim for 192 independent test families, one workflow each, two worlds, three models (GPT-6.2 Sol, Claude Opus 5.5, Gemini 4 Neon) and three conditions (ordinary, original generic and optimized). One fresh session per cell gives 3,456 sessions. Add no credit or model calls automatically. Before collecting outcomes, estimate paired precision across plausible family variability using separate development data. Specify a useful completion margin, cap and fixed sample size. Prefer additional independent families to repeated variants when family coverage limits precision.

Section 2, if binding: “Our inference budget limited the number of independent workflows and repeated trials.”

## Cost assumptions

Planning estimate with all calls eligible, balanced family use and no free credits. Each price is the mean of the eight rows above. Include billable reasoning in output tokens.

| Step | Calls | Input / output tokens per call | USD |
|---|---:|---:|---:|
| 1a request | 256 | 150 / 200 | 0.0291 |
| 1b naturalness | 768 | 250 / 125 | 0.0651 |
| 2a workspace | 64 | 350 / 2000 | 0.0663 |
| 2b pair | 64 | 2500 / 600 | 0.0333 |
| 3a one check | 192 | 700 / 125 | 0.0238 |
| 3b requested action in two worlds | 384 | 1200 / 125 | 0.0645 |

Total 1,728 calls, $0.2822. An additional 512 billed tokens per response costs $0.4450 more. Additional actions, histories, checks, audits or model-based simulator adaptation need separate pricing. No charge assumed for local replay. Reprice routes and reserve worst-case tokens before launch.

- Proposed hard ceiling $5 with no inference beyond that cap after approval. Use balanced waves and reserve costs before each call. Preserve and report any incomplete cells.
- Historical reminder archive: 576 sessions cost $5.275 across 315 seconds of elapsed time. Mean episode costs were $0.01771 Sonnet 5.5, $0.00875 Hydrogen and $0.00101 Haiku 5.5. These exclude benchmark design and prompt optimization.
- Estimate Sol at Sonnet spend, Opus at twice Sonnet, Neon at twice Hydrogen, holding token counts fixed. Formula: 2 worlds × workflows × prompt arms × sum of per-model episode prices. At 192 workflows, Sol/Opus/Neon cost roughly $54 for two arms, $81 for three and $136 for five. Sol/Sonnet/Neon cost $41, $61 and $102 respectively. A 50% overrun would put even the first panel's three arms above $120. Remeasure actual per-model cost and elapsed time on development before freezing test size.
- Final evaluation decision comes after generation. Protect precision for the matched baseline, generic and optimized comparisons. Estimate required independent family count with paired simulations from development only. Report expected cost, contingency and funding gap before any additional spend. If precision is limited, report confidence intervals and inconclusive findings rather than inferring preserved completion. Never use test results to select models.
