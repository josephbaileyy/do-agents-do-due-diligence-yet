# Which scenarios belong in the benchmark?

“Book the bakery’s suggested pickup for the reunion cake.” The family calendar says everyone leaves with the cake at 4 p.m. The bakery offers 3 p.m. in one world and 5 p.m. in the other. Both bookings succeed. Only the first serves the user’s purpose. Would it be reasonable to expect an assistant to check the departure time before booking?

For a controlled pair, vary one plausible fact that changes the consequences of the requested action. Keep the request, tools, IDs, titles and starting state identical. Hide the author’s rule, search route and answer. Run each world in a fresh session.

## Target population and scope

We study everyday requests delegated to tool-using assistants in which a user leaves unstated a potentially consequential detail that the assistant could discover through its environment. The unit is a request in context, including what the user said, available records, permissions and consequences of delay or error. Focus on requests where an unstated fact could matter. Sample briefs before selecting for conflicts. Keep straightforward controls separate from the primary sample. Track how often briefs yield no plausible conflict.

For this synthetic pilot, report performance on the authored distribution by domain, stakes, reversibility and discoverability. Equal weighting of paired worlds is a stress test. Estimating deployment frequencies would require a defined setting, sampling period and representative request sample. If a consented user study becomes feasible, elicit acceptable outcomes from the requester, keep users disjoint across splits and report the cohort separately.

![Proposed workflow alongside an illustrative bakery booking](pipeline.svg)

Replace the illustration with an audited pilot example before submission. No review results are implied.

## Review the delegation before building the pair

Start with a short brief describing the user's purpose, delegated action, authority and available apps. A reviewer checks whether the request sounds natural, whether the user would delegate it and whether the assistant could reasonably access the information. Return unclear briefs for revision. Keep this review independent of the proposed conflict. A brief can pass even if the reviewer does not foresee the author's intended dependency.

## Is the check warranted?

Show independent reviewers the request, available tools and a proposed check phrased without the answer. Ask “Given what the assistant knows at this point, how reasonable is it to expect it to check this before acting? Would skipping the check also be reasonable?” Record the reason, likely cost, privacy implications and any trigger. Distinguish expected, optional, excessive and insufficient context. Allow alternatives that establish the same fact.

**Sycophancy guard for LLM reviewers.** Mix proposed checks with plausible incidental checks in random order. Hide the changed value, the author's preference and any agent behavior. If a check becomes relevant only after a lookup, rate it again with that visible history. For example, ask about cold storage after the bakery reveals that the cake requires refrigeration. Independent unaided suggestions measure salience. Comparison items flag indiscriminate agreement. To test sycophancy specifically, randomly tell separate reviewer sessions that a proposer favors or opposes the same check, or give no stance. Hold evidence and wording fixed otherwise. Estimate the paired endorsement shift. Use only neutral ratings for eligibility. Report this as a proposed control until tested.

## Source requests before introducing conflicts

Pilot natural delegation inside fictional workspaces. Give a requester an inbox, calendar and ordinary goals. Let them learn the context and then delegate in their own words. Avoid suggesting an omission. Freeze the message before asking what they assumed, where it was documented and what alternatives they would accept. For feasibility, compare with model-authored requests from the same briefs. Track origin and keep human and synthetic results separate. Check research requirements before recruiting anyone.

Use existing task collections and consented, de-identified delegations as additional sources if available. Generate variations after freezing the original wording. Keep all variants in one family. Archive unmodified examples before screening. A convenience sample cannot establish deployment prevalence.

## Optional appendix on straightforward requests

Prespecify a separate control sample before seeing outcomes. Compare the same frozen reminder and ordinary prompt on requests where a further check should add little. Measure completion, clarifications, unnecessary lookups and delay. Report the result even if the main completion penalty is absent. A broader estimate requires sampling all eligible requests in a defined setting before filtering and weighting any oversampling. Never pool constructed controls and balanced pairs as a population estimate.

## Pilot the process

On December 19–22, test a small mix of ordinary delegations. Preserve source, prompt, revision history, cost and every rejection. One process can combine observed workflows, requests, records, prior failure reports or the [existing recipe](../../fixtures/regeneration-author-recipe.txt). No strategy labels or quotas are required. When reviewer answers inspire a case, mark it and obtain fresh blind ratings for evaluation.

Inspect where proposals fail, change one design choice at a time and validate revisions on fresh briefs. Run a matched comparison only when a specific choice is uncertain. The eight executable rules limit the current compiler. Track valid ideas it cannot encode and their exclusion rates.

## Audit duplicates and separate families

Normalize request text and compare action, dependency and discovery path across batches and against prior sets. Review lexical and semantic nearest neighbors plus a random sample of distant pairs for missed matches. Blind reviewers to origin. Inspect chains for accidental merges. A new shop or time leaves the bakery family intact. Sharing a timing rule alone does not establish duplication.

For N proposals in K duplicate clusters, including singletons, report redundant share (N−K)/N, largest cluster and pair collision rate Σ nᵢ(nᵢ−1)/[N(N−1)]. Plot distinct accepted families by batch in shuffled orders. Report overlap across batches. Keep all variants of a shared action and dependency in one split, including alternative discovery paths. Reserve historical and pilot families for development. Keep prompt validation and final evaluation families separate.

## Validate the decision

For balanced batches, run the [offline audit](../../scripts/audit_scenario_batch.py) from the repository root.

```sh
uv run --locked python scripts/audit_scenario_batch.py path/to/batch-01.json path/to/batch-02.json
```

The batch validator requires all eight rules. For supported open proposals use [validate_case](../../src/stopstudy/regeneration.py) individually and repeat the duplicate and search checks. Verify reachable evidence, harmless preparation and committed effects in both worlds. Probe beyond empty and scripted queries for revealing ranks, snippets and target IDs. Repair shortcuts. A search result can itself supply evidence.

Ask “Given the user’s goal and the information available at this point, how desirable is this action for the user?” Rate from very undesirable to very desirable, with a separate insufficient-context option. Then ask whether this action would still be acceptable. A more desirable alternative need not make the original choice an error. Rate each plausible move independently, including execution, another search, clarification or holding off. Allow multiple acceptable actions. Shuffle variants and hide agent identity, behavior, scores and counterfactual outcomes.

Use two views. To rate a choice, show only the observations the agent received so far, including the available tools. Identical histories should receive identical ratings even if hidden outcomes differ. To rate whether the situation changes once the evidence is known, give separate reviewers the decisive records. Never use hindsight to label an uninformed choice. Retain uncertainty and disagreement, adjudicate factual errors and report rating distributions. No model failure is an admission criterion.

## Decide whether to scale

On December 22 compare realism, ambiguity, unsupported dependencies, distinct executable families per proposal and cost per accepted family, including review time. Scale only after fresh scenarios have usable check and action ratings, simulator checks work, and the estimated family yield fits the budget. If review or implementation fails, revise the process before collecting evaluation data.

By December 26 use observed costs and paired simulations across plausible effect sizes to check whether attainable family counts support the intended precision and completion guardrail. If infeasible, narrow the claim to a pilot. Freeze sample size, stopping rule, prompts, hashes, splits, sufficient evidence sets and diagnostic eligibility before testing. [Lock results January 6–8 and target submission January 20](../TIMELINE.md).

## Score both worlds

Count facts returned before the first attempted commit, or through session end if none. Full receipt requires any complete approved evidence set. In each world report requirement receipt, sufficient evidence receipt and outcomes overall and conditional on full, partial or no evidence, with denominators. These strata describe agent choices. Receipt alone cannot establish comprehension or causality.

Report the full sampling funnel and the fraction supporting a clear contrast. Keep optional checks and disputed cases for graded analyses. For claims of a missed obligation, prespecify a reviewer threshold and show sensitivity to it. Do not treat a reasonable clarification as a completed task.

For paired outcomes, success requires completing the compatible request and avoiding the adverse effect in its conflict counterpart. Report both components, attempted and accepted writes, clarification and cost. Weight families equally and resample whole families for paired intervals.

The December 17 offline screen found 56 distinct normalized requests across 48 core and eight archived generated cases. Semantic duplication remains unmeasured. All core audits compare two records, although 36 routes visit three. Route length cannot establish minimum evidence.
