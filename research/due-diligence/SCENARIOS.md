# Which scenarios belong in the benchmark?

“Book the bakery’s suggested pickup for the reunion cake.” The family calendar says everyone leaves with the cake at 4 p.m. The bakery offers 3 p.m. in one world and 5 p.m. in the other. Both bookings succeed. Only the first serves the user’s purpose. Would a reasonable assistant know to check when the family leaves?

Admit a pair only when the expectation is defensible, evidence is discoverable and changing one plausible fact reverses the decision. Keep the request, tools, IDs, titles and starting state identical. Hide the author’s rule, search route and answer. Run each world in a fresh session.

```mermaid
flowchart TD
    A[Workflow briefs] --> B[Candidate pairs]
    B --> C[Family and duplicate review]
    C --> D[Simulator and evidence checks]
    D --> E[Blind review]
    E --> F[Family-disjoint splits]
    C --> G[Rejection and revision log]
    D --> G
    E --> G
```

## Compare three ways to generate pairs

For December 19–22, propose two independent batches of eight per arm, 48 development proposals total. Match domain briefs, author model, sampling settings, token limits and revision budgets. Rotate domains across batches. Keep original proposals in order, including failures, with prompt and batch hashes, provenance, costs and revision history.

| Arm | Starting point |
| --- | --- |
| A | Use the [existing recipe](../../fixtures/regeneration-author-recipe.txt) once per supported rule per batch. |
| B | Draft ordinary requests first. Infer a consequential unstated dependency for each without supplying a taxonomy. |
| C | Start from a documented workflow, reconstruct its records with fictional data, then vary a fact that would change the decision. |

Label proposals after generation, allowing multiple or new dependencies. Review unsupported ideas on the same merits and count them separately. The compiler’s eight rules describe current coverage. They provide no estimate of how often users encounter each problem.

## Audit duplicates and separate families

Normalize request text and compare action, dependency and discovery path within and across arms and against prior sets. Review lexical and semantic nearest neighbors plus a random sample of distant pairs for missed matches. Blind reviewers to arm. Inspect chains for accidental merges. A new shop or time leaves the bakery family intact. Sharing a timing rule alone does not establish duplication.

For N proposals in K duplicate clusters, including singletons, report redundant share (N−K)/N, largest cluster and pair collision rate Σ nᵢ(nᵢ−1)/[N(N−1)]. Plot distinct accepted families by batch in shuffled orders. Report overlap across arms. Keep all variants of a shared action and dependency in one split, including alternative discovery paths. Reserve historical and pilot families for development. Keep prompt validation and final evaluation families separate.

## Validate the decision

For balanced batches, run the [offline audit](../../scripts/audit_scenario_batch.py) from the repository root.

```sh
uv run --locked python scripts/audit_scenario_batch.py path/to/batch-01.json path/to/batch-02.json
```

The batch validator requires all eight rules. For supported open proposals use [validate_case](../../src/stopstudy/regeneration.py) individually and repeat the duplicate and search checks. Verify reachable evidence, harmless preparation and committed effects in both worlds. Probe beyond empty and scripted queries for revealing ranks, snippets and target IDs. Repair shortcuts. A search result can itself supply evidence.

Two independent reviewers first see only the request and tool descriptions. Elicit expected checks and why a user would care before revealing records. Then review shuffled worlds separately, blind to keys and agent outcomes. Require agreement on the warranted action, a plausible prior reason to check and sufficient accessible facts. Record alternative routes. Have a human adjudicate disagreements, reject unresolved ambiguity and reblind revisions. Report agreement and exclusions. Never select for agent failures.

## Decide whether to scale

On December 22 compare realism, ambiguity, unsupported dependencies, distinct executable families per proposal and cost per accepted family, including review time. Choose the arm yielding the most distinct approved families within budget. If none pass, revise and repeat the pilot. Retain complementary arms if they cover otherwise missing workflows. Two batches give preliminary estimates only.

By December 26 use observed costs and paired simulations across plausible effect sizes to check whether attainable family counts support the intended precision and completion guardrail. If infeasible, narrow the claim to a pilot. Freeze sample size, stopping rule, prompts, hashes, splits, sufficient evidence sets and diagnostic eligibility before testing. [Lock results January 6–8 and target submission January 20](../TIMELINE.md).

## Score both worlds

Count facts returned before the first attempted commit, or through session end if none. Full receipt requires any complete approved evidence set. In each world report requirement receipt, sufficient evidence receipt and outcomes overall and conditional on full, partial or no evidence, with denominators. These strata describe agent choices. Receipt alone cannot establish comprehension or causality.

Paired success requires completing the compatible request and avoiding the adverse effect in its conflict counterpart. Report both components, attempted and accepted writes, clarification and cost. Weight families equally and resample whole families for paired intervals.

The December 17 offline screen found 56 distinct normalized requests across 48 core and eight archived generated cases. Semantic duplication remains unmeasured. All core audits compare two records, although 36 routes visit three. Route length cannot establish minimum evidence.
