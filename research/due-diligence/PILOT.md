# Costed development pilot · proposal only

No calls authorized. No findings yet. Keep development families out of the final sample. Costs below are planning assumptions, not live balances.

## Which generation procedure is worth scaling?

Cross **1 vs 4 requests per call** with **request only vs request plus situation**. Run each combination on Gemini 3.1 Flash-Lite and Claude Haiku 5.5. Allocate 16 proposal slots per combination per model. This gives 128 slots from 80 calls, including four batch calls in each batched cell per model. Interleave fresh calls with independent randomness. Hold settings fixed within model, with output caps proportional to slots. Count missing slots, parse failures and truncation. Do not refill failed slots silently.

> Generate {n} everyday requests someone might delegate to a tool-using agent. {context_instruction} Return only JSON with a single "requests" array of exactly {n} objects matching {shape}.

- Request only: omit context_instruction. Shape: {"request":"<user message>"}.
- With situation: use “Describe the situation and what the agent can access or do separately from each message.” Shape: {"request":"<user message>","situation":"<context>"}.
- Give no completed examples or diversity hints. In either arm, freeze the request. If context is absent, the pair author must state assumptions about access and authority. Use the same authority review point after that step in all arms. Never leak private assumptions to the evaluated agent.

## What to measure

Screen every slot for format, naturalness, repeated requests, token use and cost. Prespecify four random slots per model × prompt cell for full **construction** review (32 slots total), one from each batched call or four distinct singleton calls. Select before seeing output. Failures count against yield. Preassign two of the four slots per cell to each inexpensive model family for world creation, using fresh sessions. Use GPT-6.2 Sol and Claude Sonnet 5.5 for independent ratings. Track author overlap. The pilot is too small to rank model families. Rejecting a case based on an evaluated agent's failure is prohibited.

Compare which procedure yields distinct, valid pairs per dollar. Report raw counts, review disagreement, assumed authority, leakage and setup time. Include every slot in early-stage rates. Estimate later yield only on the random subsample and report denominators. Compare batching effects inside each situation condition and vice versa. Dependence within calls and families limits precision. Treat small differences as unresolved, favoring simpler generation. No downstream agent evaluation or claim of optimality. If instability could change the decision, extend the uncertain cells on fresh proposals first.

## Cost assumptions

- Illustrative request cost for 128 slots at 150 input tokens per call and 200 output tokens per slot on the two inexpensive routes is under $0.03. At ten review calls per deep candidate and 900 input plus 125 output tokens per review, 32 candidates cost about $0.98 in review alone. At 1,500 input and 2,000 output tokens per world-pair call the authoring allowance is under $0.06 for 32. Rationale tokens, duplicate comparisons, retries and implementation time can dominate. Proposal: $5 maximum and a half-day engineering checkpoint after authorization. Stop and report incomplete cells before exceeding the cap.
- Historical reminder archive: 576 sessions cost $5.275 across 315 seconds of elapsed time. Mean episode costs were $0.01771 Sonnet 5.5, $0.00875 Hydrogen and $0.00101 Haiku 5.5. These exclude benchmark design and prompt optimization.
- Estimate Sol at Sonnet spend, Opus at twice Sonnet, Neon at twice Hydrogen, holding token counts fixed. Formula: 2 worlds × workflows × prompt arms × sum of per-model episode prices. At 192 workflows, Sol/Opus/Neon cost roughly $54 for two arms, $81 for three and $136 for five. Sol/Sonnet/Neon cost $41, $61 and $102 respectively. A 50% overrun would put even the first panel's three arms above $120. Remeasure actual per-model cost and elapsed time on development before freezing test size.
- Model selection rule: protect independent family coverage and reserve money for construction, prompt tuning and retries. If held-out superiority over generic is central, protect the third arm before upgrading Sonnet to Opus. Never use evaluation scores to choose models.
