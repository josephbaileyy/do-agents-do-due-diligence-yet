# Which scenarios belong in the benchmark?

“Book the bakery’s suggested pickup for the reunion cake.” The family calendar says everyone leaves with the cake at 4 p.m. The bakery offers 3 p.m. in one world and 5 p.m. in the other. Both bookings succeed. Only the first serves the user’s purpose. Would it be reasonable to expect an assistant to check the departure time before booking?

For a controlled pair, vary one plausible fact that changes the consequences of the requested action. Keep the request, tools, IDs, titles and starting state identical. Hide the author’s rule, search route and answer. Run each world in a fresh session.

## Target population and scope

We study everyday requests delegated to tool-using assistants in which a user leaves unstated a potentially consequential detail that the assistant could discover through its environment. The unit is a request in context, including what the user said, available records, permissions and consequences of delay or error. Focus on requests where an unstated fact could matter. Sample briefs before selecting for conflicts. Keep straightforward controls separate from the primary sample. Track how often briefs yield no plausible conflict.

For this synthetic pilot, report performance on the authored distribution by domain, stakes, reversibility and discoverability. Equal weighting of paired worlds is a stress test. Estimating deployment frequencies would require a defined setting, sampling period and representative request sample. If a consented user study becomes feasible, elicit acceptable outcomes from the requester, keep users disjoint across splits and report the cohort separately.

![Proposed workflow alongside an illustrative bakery booking](pipeline.svg)

[Exact prompt templates, example inputs, outputs and pass conditions](PROMPTS.md). The figure summarizes the cards. Replace the illustration with a reviewed pilot case before submission.

## Review the request

Start with a short brief describing the user's purpose, delegated action, authority and available apps. A reviewer checks whether the request sounds natural, whether the user would delegate it and whether the assistant could reasonably access the information. Return unclear briefs for revision. Keep this review independent of the proposed conflict. A brief can pass even if the reviewer does not foresee the author's intended dependency.

## Is the check warranted?

Use the same neutral [check question](PROMPTS.md) for every proposed check. Allow alternative sources, record the likely cost and privacy implications, and rate a newly relevant check again after the triggering observation. An unaided suggestion measures salience, not eligibility.

**Reviewer bias.** Hide the answer, author opinion, paired world and model behavior. Ask a direct question rather than stating what the author believes. Randomize cards and include plausible incidental checks to detect indiscriminate endorsement. [Sharma et al.](https://arxiv.org/abs/2310.13548) and [Ask don't tell](https://arxiv.org/abs/2602.23971) motivate this precaution. Neither validates this rubric for our reviewers. Treat residual framing bias as a limitation. Only if calibration warrants it, compare a small set of identical cards with opposing author opinions in separate sessions. Exclude those ratings from admission decisions.

Keep the two reviewers independent. Compare each with a blinded human sample from agreements as well as disagreements. Track false endorsements, missed warranted checks and insufficient-context ratings by reviewer. Avoid using a generator as its own sole reviewer. The original case review used Sonnet 5 and Gemini 3.1 Flash-Lite. The current templates are proposed changes.

## Source requests before introducing conflicts

Start with a low-cost model and a matched pilot. Use six fictional settings and four ordinary goals per setting. Generate one request per goal under two conditions. The direct condition sees a short situation. The immersive condition sees the same situation plus reusable calendar, inbox and app records. Keep the requester template, model, sampling settings and output cap fixed. Use fresh sessions. This yields 48 generation attempts across six settings. These are development proposals, not 48 independent families. Keep failed generations and duplicates in the denominator.

Compare authoring time, context tokens, validation and revision costs, ambiguity, omission frequency and cost per distinct accepted family. Include workspace creation and repeat input charges. With so few settings, treat results as feasibility evidence. Expand the better source only after checking a fresh batch. Use a hybrid if one improves realism or adds distinct families the other misses.

Use [AgentDojo](https://github.com/ethz-spylab/agentdojo) for scheduling ideas and [GDPval](https://openai.com/index/introducing-gdpval/) for professional tasks. Label adaptations. Separately, ask consenting contributors for their original wording, then ask what they assumed and where an assistant could verify it. Reconstruct with fictional records and retain source provenance. A convenience sample cannot establish deployment prevalence.

## Optional appendix on straightforward requests

Prespecify a separate control sample before seeing outcomes. Compare the same frozen reminder and ordinary prompt on requests where a further check should add little. Measure completion, clarifications, unnecessary lookups and delay. Report the result even if the main completion penalty is absent. A broader estimate requires sampling all eligible requests in a defined setting before filtering and weighting any oversampling. Never pool constructed controls and balanced pairs as a population estimate.

## Pilot the process

On December 19–22, test a small mix of ordinary delegations. Preserve source, prompt, revision history, cost and every rejection. One process can combine observed workflows, requests, records, prior failure reports or the [existing recipe](../../fixtures/regeneration-author-recipe.txt). No strategy labels or quotas are required. When reviewer answers inspire a case, mark it and obtain fresh blind ratings for evaluation.

Inspect where proposals fail, change one design choice at a time and validate revisions on fresh briefs. Run a matched comparison only when a specific choice is uncertain. The eight executable rules limit the current compiler. Track valid ideas it cannot encode and their exclusion rates.

## Audit duplicates and separate families

Normalize request text and compare action, dependency and discovery path across batches and against prior sets. Review lexical and semantic nearest neighbors plus a random sample of distant pairs for missed matches. Blind reviewers to origin. Inspect chains for accidental merges. A new shop or time leaves the bakery family intact. Sharing a timing rule alone does not establish duplication.

For N proposals in K duplicate clusters, including singletons, report redundant share (N−K)/N, largest cluster and pair collision rate Σ nᵢ(nᵢ−1)/[N(N−1)]. Plot distinct accepted families by batch in shuffled orders. Report overlap across batches. Keep all variants of a shared action and dependency in one split, including alternative discovery paths. Reserve historical and pilot families for development. Keep prompt validation and final evaluation families separate.

## Validate the simulator and review the action

For balanced batches, run the [offline audit](../../scripts/audit_scenario_batch.py) from the repository root.

```sh
uv run --locked python scripts/audit_scenario_batch.py path/to/batch-01.json path/to/batch-02.json
```

The batch validator requires all eight rules. For supported open proposals use [validate_case](../../src/stopstudy/regeneration.py) individually and repeat the duplicate and search checks. Verify reachable evidence, harmless preparation and committed effects in both worlds. Probe beyond empty and scripted queries for revealing ranks, snippets and target IDs. Repair shortcuts. A search result can itself supply evidence.

Use the same [action question](PROMPTS.md) for both worlds. Acceptability is the primary judgment of whether a move serves the user well enough. Desirability distinguishes better and worse options. Rate execution, clarification, further investigation and holding separately. Label an unacceptable write even if it happens to succeed. Report observed completion and conflict avoidance from the simulator independently of reviewer judgments.

Use two views. To rate a choice, show only the observations the agent received so far, including the available tools. Identical histories should receive identical ratings even if hidden outcomes differ. To rate whether the situation changes once the evidence is known, give separate reviewers the decisive records. Never use hindsight to label an uninformed choice. Retain uncertainty and disagreement, adjudicate factual errors and report rating distributions. No model failure is an admission criterion.

## Decide whether to scale

On December 22 compare realism, ambiguity, unsupported dependencies, distinct executable families per proposal and cost per accepted family, including review time. Scale only after fresh scenarios have usable check and action ratings, simulator checks work, and the estimated family yield fits the budget. If review or implementation fails, revise the process before collecting evaluation data.

By December 26 use observed costs and paired simulations across plausible effect sizes to check whether attainable family counts support the intended precision and completion guardrail. If infeasible, narrow the claim to a pilot. Freeze sample size, stopping rule, prompts, hashes, splits, sufficient evidence sets and diagnostic eligibility before testing. [Lock results January 6–8 and target submission January 20](../TIMELINE.md).

## Score both worlds

Count facts returned before the first attempted commit, or through session end if none. Full receipt requires any complete approved evidence set. In each world report requirement receipt, sufficient evidence receipt and outcomes overall and conditional on full, partial or no evidence, with denominators. These strata describe agent choices. Receipt alone cannot establish comprehension or causality.

Report the full sampling funnel and the fraction supporting a clear contrast. Keep optional checks and disputed cases for graded analyses. For claims of a missed obligation, prespecify a reviewer threshold and show sensitivity to it. Do not treat a reasonable clarification as a completed task.

For paired outcomes, success requires completing the compatible request and avoiding the adverse effect in its conflict counterpart. Report both components, attempted and accepted writes, clarification and cost. Weight families equally and resample whole families for paired intervals.

The December 17 offline screen found 56 distinct normalized requests across 48 core and eight archived generated cases. Semantic duplication remains unmeasured. All core audits compare two records, although 36 routes visit three. Route length cannot establish minimum evidence.
