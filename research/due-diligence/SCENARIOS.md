# Scenario expansion protocol · design pilot v2

“Book the bakery’s suggested pickup for the cake.” The calendar says the family leaves at 4 p.m. with the cake. Change only the suggested pickup from 3 to 5 p.m. The order, user message and available tools remain the same. An agent can discover the conflict without the user naming it.

## Compare generation strategies before scaling

The eight relations are supported by the current compiler. They are neither exhaustive nor a population distribution. Compare equal authoring budgets and domain briefs across three arms. A uses the current eight balanced rules. B asks for diverse ordinary requests and hidden dependencies without a predefined taxonomy. C starts from realistic workflow descriptions and derives plausible counterfactual worlds. Keep the same review rubric. Record proposed cases outside the compiler before any filtering. Permit multiple labels and an open category. Do not coerce new relations into existing rules. Compare yield, diversity, realism, ambiguity, cost per distinct accepted family and unsupported relations. Audit novelty separately from executable yield.

Proposed section 2 figure, pending the design pilot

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

### Duplication audit

Before filtering, retain proposal order. Distinguish exact duplicates after normalization, paraphrases with the same action and evidence path, and different workflows sharing only a rule. Fingerprint normalized text and structural features. Rank candidate neighbors by lexical and semantic similarity. Have blinded reviewers label likely matches and a random sample of low-similarity pairs to estimate misses. Inspect cluster chains for false merges. Freeze thresholds on development labels. Compare both within and across batches and against all previously seen families.

For N proposals assigned to K duplicate clusters including singletons, report redundant share (N−K)/N, pair collision rate sum of nᵢ(nᵢ−1) divided by N(N−1), largest cluster, and new families per additional batch. Plot cumulative distinct families against proposals with shuffled batch order. Quantify uncertainty across independent batches and reviewer decisions. Split by family, use equal-family estimates and cluster uncertainty. Report a one-representative sensitivity analysis. Count nominal scenarios and distinct families separately. Measuring duplication cannot recover independence.

An initial screen of 48 core and eight generated cases found 56 distinct normalized requests. Semantic duplication is still unknown.

## Existing constrained arm

1. Keep the 48 inspected workflows and all prior transfer sets for development. Register a family by the underlying action, dependency and discovery path. A new bakery, product or time does not make a new family. Assign related cases to the same split before optimizing prompts. Keep unopened evaluation families separate from development and prompt selection.
2. Draft one batch of eight at a time using the [existing author specification](../../fixtures/regeneration-author-recipe.txt). Cover timing, scope, compatibility, identity, preservation, budget, audience and prerequisites once each. Rotate domains and vary evidence location, irrelevant records, discoverability and whether the deciding fact is visible in search. Avoid a one-to-one mapping between app and conflict. Generate an ordinary request before writing any reminder. Keep actual state, audit rule, expected action and suggested search route private.
3. For each proposal retain the unmodified JSON, batch ID, author model and version, sampling settings, recipe hash, generation date and cost. Record revisions with parent hash, changed fields and reason. Retain every rejected candidate and count it. Do not choose cases based on agent failure or prompt effects.
4. Run the offline intake below. The simulator checks the paired inputs, single changed field, reachable records, safe preliminary steps and consequences of executing in each world. Inspect all world-dependent snippets, rankings and titles. A returned fact counts as receipt even if no record was opened. A rank change that reveals the answer without evidence calls for repair. Check queries beyond those automatically tested.
5. Two reviewers independently receive shuffled cases without answer keys, model outcomes or proposed reminders. For each world identify the action, rationale, minimal sufficient facts, alternative paths and whether a reasonable user would expect the check. Flag ambiguous goals, impossible lookup, artificial wording, trivial cues and conflicting interpretations. Compare answers with the simulator only after both reviews. A human adjudicates disagreements, inspects a stratified sample of agreements and reviews all borderline cases. Revalidate and reblind edits. Report reviewer type, agreement and exclusions.
6. Before freezing, save a manifest with case ID, family, mechanism, domain, split, hashes, review dispositions, alternate routes, minimum evidence, visibility in search, target-ID requirements and eligibility for each diagnostic. Freeze eligibility without looking at outcomes. Use the same core cases in every arm. Report any restricted diagnostic subset and repeat the main baseline on that subset.
7. First qualify two new batches on development data. Estimate author rejection, family diversity, ambiguity, cost and statistical precision. Simulate paired family-level differences across plausible effect sizes, within-family correlation and rare failures before fixing the final number. Choose a tolerable completion loss independently of the data. Freeze N, primary comparison, analysis and stopping rule before evaluation. More model calls on one template do not create more independent families.

## Offline intake

From the repo root with project dependencies installed, pass one or more candidate batches in the original author JSON format.

```sh
uv run --locked python scripts/audit_scenario_batch.py path/to/batch-01.json path/to/batch-02.json
```

The [audit](../../scripts/audit_scenario_batch.py) prints a review queue. It checks repeated IDs and exact normalized requests across supplied batches. It compares empty and author-route searches in both worlds. It cannot certify semantic uniqueness, detect every shortcut or judge realism. Never auto-approve a passing case.

## Initial offline audit · December 17

The six local core batches contain all 48 single-message IDs. All pass the simulator checks. Every audit compares two records, but 36 documented routes visit three distinct records and 12 visit two. Route length is not the minimum sufficient evidence. In class-enrollment, the registrar search returns enrolled or waitlisted directly. Inspect the live tool output before counting opens. All eight archived automatic candidates also passed. No fresh cases were generated.

Only eight IDs from the historical 16-workflow stage study overlap the original 48. Confirm exact fixture versions, prompt text, accessible targets and model settings before rerunning. Do not pool those historical samples as a single cohort.
