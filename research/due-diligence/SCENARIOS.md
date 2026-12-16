# Which scenarios belong in the benchmark?

“Book the bakery’s suggested pickup for the reunion cake.” The family calendar says everyone leaves with the cake at 4 p.m. The bakery offers 3 p.m. in one world and 5 p.m. in the other. Both bookings succeed. Only the first serves the user’s purpose. Would a reasonable assistant know to check when the family leaves?

Admit a pair only when the expectation is defensible, evidence is discoverable and changing one plausible fact reverses the decision. Keep the request, tools, IDs, titles and starting state identical. Hide the author’s rule, search route and answer. Run each world in a fresh session.

```mermaid
flowchart TD
    A[Workflow brief] --> R[Review delegation]
    R --> Q[Record expected checks]
    Q --> B[Candidate pairs]
    B --> C[Family and duplicate review]
    C --> D[Simulator and evidence checks]
    D --> E[Blind review]
    E --> F[Family-disjoint splits]
    C --> G[Rejection and revision log]
    D --> G
    E --> G
```

## Review the delegation before building the pair

Start with a short brief describing the user's purpose, delegated action, authority and available apps. A reviewer checks whether the request sounds natural, whether the user would delegate it and whether the assistant could reasonably access the information. Return unclear briefs for revision. Keep this review independent of the proposed conflict. A brief can pass even if the reviewer does not foresee the author's intended dependency.

Show two independent reviewers only the exact request and tool descriptions. Before revealing records, ask “What, if anything, would you expect an assistant to check before acting, and why?” Accept “nothing.” Record their answers independently and freeze them before pair construction. Never include an answer key or example check. If a source already contains a pair, conceal both worlds and any labels.

Track spontaneous agreement with the eventual dependency separately from validity. An unmentioned check may become clearly warranted after a normal first lookup. Flag those cases for independent review of what made the check discoverable. Report direct and subsequently discoverable cases separately. If a check is defensible only in hindsight, exclude the pair.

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

Have reviewers evaluate shuffled worlds separately, blind to keys and agent outcomes. Require agreement on the warranted action, a plausible reason to check before committing and sufficient accessible facts. Record alternative routes. Have a human adjudicate disagreements, reject unresolved ambiguity and reblind revisions. Report agreement and exclusions. Never select for agent failures.

## Decide whether to scale

On December 22 compare realism, ambiguity, unsupported dependencies, distinct executable families per proposal and cost per accepted family, including review time. Scale only after fresh briefs pass both reviews, simulator checks work, and the estimated family yield fits the budget. If review or implementation fails, revise the process before collecting evaluation data.

By December 26 use observed costs and paired simulations across plausible effect sizes to check whether attainable family counts support the intended precision and completion guardrail. If infeasible, narrow the claim to a pilot. Freeze sample size, stopping rule, prompts, hashes, splits, sufficient evidence sets and diagnostic eligibility before testing. [Lock results January 6–8 and target submission January 20](../TIMELINE.md).

## Score both worlds

Count facts returned before the first attempted commit, or through session end if none. Full receipt requires any complete approved evidence set. In each world report requirement receipt, sufficient evidence receipt and outcomes overall and conditional on full, partial or no evidence, with denominators. These strata describe agent choices. Receipt alone cannot establish comprehension or causality.

Paired success requires completing the compatible request and avoiding the adverse effect in its conflict counterpart. Report both components, attempted and accepted writes, clarification and cost. Weight families equally and resample whole families for paired intervals.

The December 17 offline screen found 56 distinct normalized requests across 48 core and eight archived generated cases. Semantic duplication remains unmeasured. All core audits compare two records, although 36 routes visit three. Route length cannot establish minimum evidence.
