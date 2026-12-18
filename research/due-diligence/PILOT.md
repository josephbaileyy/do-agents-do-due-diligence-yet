# Costed development pilot · proposal only

No calls authorized. No findings yet. Keep development families out of the final sample. Costs below are planning assumptions, not live balances.

## Which generation procedure is worth scaling?

Cross **1 vs 4 requests per call** with **request only vs request plus situation**. Block by six request generators. For each generator and each of four cells allocate eight slots. Each model makes 16 singleton calls and four batch calls, producing 32 slots. Total: 192 slots, 120 calls. Interleave fresh calls with independent randomness. Hold settings fixed within model, with output caps proportional to slots. Count missing slots, parse failures and truncation. Do not refill failed slots silently.

> Generate {n} everyday requests someone might delegate to a tool-using agent. {context_instruction} Return only JSON with a single "requests" array of exactly {n} objects matching {shape}.

- Request only: omit context_instruction. Shape: {"request":"<user message>"}.
- With situation: use “Describe the situation and what the agent can access or do separately from each message.” Shape: {"request":"<user message>","situation":"<context>"}.
- Give no completed examples or diversity hints. In either arm, freeze the request. If context is absent, the pair author must state assumptions about access and authority. Use the same authority review point after that step in all arms. Never leak private assumptions to the evaluated agent.

## Proposed request generators

| Family | Candidate route | Input / output USD per million tokens |
| --- | --- | ---: |
| OpenAI | openai/gpt-6-luna | 0.10 / 0.50 |
| Google | google/gemini-3.1-flash-lite | 0.125 / 0.75 |
| Anthropic | anthropic/claude-haiku-5.5 | 0.10 / 0.50 |
| Meta | meta/muse-ember-1.1 | 0.07 / 0.35 |
| xAI | x-ai/grok-4.7 | 2.00 / 6.00 |
| Qwen | qwen/qwen3.5-35b-a3b | 0.065 / 0.75 |

Illustrative December 18 OpenRouter rates. Verify actual routes, token accounting and budget caps before launch. Check direct Gemini and Tinker access, quotas and model equivalence before relying on them. A route change can change behavior. Keep it fixed within model, and never silently substitute a checkpoint. No key limits or balances belong in public artifacts.

## What to measure

Screen every slot for format, naturalness, duplication, token use and cost. Before collection, draw two slots per generator × prompt cell for full construction review (48 slots total), one from each batched call or two distinct singleton calls. Failures count against yield. Randomly assign one selected slot per cell to Haiku and one to Flash-Lite for world creation in fresh sessions. Use GPT-6.2 Sol and Claude Sonnet 5.5 for independent blind ratings. Track shared author, reviewer and evaluation families. Log review disagreements. Do not select tasks based on agent failures.

Compare request-family coverage with equal-size subsamples of the two-generator pool. Report the number of distinct families lost when each generator is omitted, with uncertainty over batched draws. Keep format and constructibility losses visible. The sample supports screening, not reliable rankings of six models.

Compare which procedure yields distinct, valid pairs per dollar. Report raw counts, review disagreement, assumed authority, leakage and setup time. Include every slot in early-stage rates. Estimate later yield only on the random subsample and report denominators. Compare batching effects inside each situation condition and vice versa. Dependence within calls and families limits precision. Treat small differences as unresolved, favoring simpler generation. No downstream agent evaluation or claim of optimality. If instability could change the decision, extend the uncertain cells on fresh proposals first.

## Cost assumptions

- 20 calls × 150 input tokens and 32 slots × 200 output tokens per generator at the listed rates yield $0.064 in total request costs. Assume $0.00305 per review at 900 input and 125 output tokens on either reviewer. Two naturalness ratings on all 192 slots cost $1.17. Ten additional ratings per deep slot cost $1.46. Paired worlds at 1,500 input and 2,000 output tokens per call cost about $0.07 for 48. Total roughly $2.77 before retries, extra reasoning, duplicate checks and overhead. Proposed hard ceiling $5 and half-day engineering checkpoint after approval. Use balanced waves and reserve costs before each call. Preserve and report any incomplete cells.
- Historical reminder archive: 576 sessions cost $5.275 across 315 seconds of elapsed time. Mean episode costs were $0.01771 Sonnet 5.5, $0.00875 Hydrogen and $0.00101 Haiku 5.5. These exclude benchmark design and prompt optimization.
- Estimate Sol at Sonnet spend, Opus at twice Sonnet, Neon at twice Hydrogen, holding token counts fixed. Formula: 2 worlds × workflows × prompt arms × sum of per-model episode prices. At 192 workflows, Sol/Opus/Neon cost roughly $54 for two arms, $81 for three and $136 for five. Sol/Sonnet/Neon cost $41, $61 and $102 respectively. A 50% overrun would put even the first panel's three arms above $120. Remeasure actual per-model cost and elapsed time on development before freezing test size.
- Final evaluation decision comes after generation. Protect precision for the matched baseline, generic and optimized comparisons. Estimate required independent family count with paired simulations from development only. Report expected cost, contingency and funding gap before any additional spend. If precision is limited, report confidence intervals and inconclusive findings rather than inferring preserved completion. Never use test results to select models.
