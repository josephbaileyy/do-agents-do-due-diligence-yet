# Do Agents Do Due Diligence Yet?

Can agents identify what they need to know before acting, without becoming unnecessarily reluctant to act?

[Schedule](../TIMELINE.md) · [Benchmark design](SCENARIOS.md) · [Pilot prompts](PROMPTS.md) · [Study decisions](EXPERIMENTS.md) · [Draft passages](REPORT-DRAFT.md)

## 1. Introduction and related work

Would you order the suggested box of 16 cupcakes for a celebration with 18 guests? The user never mentions quantity. The agent could check the calendar.

[AgentAbstain](https://arxiv.org/abs/2607.10059) pairs act and abstain tasks and includes runtime risk discovery. [SafeActBench](https://arxiv.org/abs/2610.07753) evaluates evidence-grounded actions, including premature action, missed action and evidence withholding. In one SafeActBench harness comparison fewer premature actions coincided with more failures to act. Section 4 tests whether that pattern recurs under prompting and whether a reusable instruction can improve avoidance while preserving completion. Our question is whether an agent discovers an unstated dependency under the same request in both worlds, and how general prompts change retrieval and useful work. Establish the distinction empirically. Do not assume other tasks are easier.

We study everyday requests delegated to tool-using assistants in which a user leaves unstated a potentially consequential detail that the assistant could discover through its environment. A request in its workspace context is the sampling unit. Our constructed cases test sensitivity to that context. Their frequencies cannot estimate how often real users encounter conflicts.

## 2. Benchmark

Develop direct generation first. Defer other sources to [the source review](SOURCES.md). Use multiple generators to reduce dependence on any one model’s defaults. Describe observed overlap without inferring differences in training data. Define the sampling frame and exclusions, including briefs that yield no informative pair. Show one pair and the generation figure. Reserve straightforward controls for a separate appendix analysis. Explain the reviewer standard, family split, optional search, actual consequences and scoring. A successful action can occur without verification. Document which facts arrived through search snippets, opened records or alternative sources.

### Transferability

Hold out families and shared workspaces before prompt selection. Report within-benchmark transfer first. Cross-source tests require an optional lookup, an executable action and a measurable consequence in both worlds. Native completion alone cannot establish conflict avoidance. See the [external feasibility screen](SOURCES.md).

### Proposed model panel

Prefer GPT-6.2 Sol, Claude Opus 5.5 and Gemini 4 Neon. After construction and development, measure per-session costs and forecast paired family-level precision. Compare the cost of additional independent families with the remaining verified funds before changing the panel. Use [the pre-pilot reuse policy](PILOT.md) for all splits. If the priority comparison is unaffordable, document the gap and consider additional funding, a narrower claim or a lower-cost panel before opening test outcomes. Freeze routes, versions, effort and budgets. See the [pilot and cost plan](PILOT.md).

## 3. Did the agent check, and did it act correctly?

Lead with the [archived cross-tabulation](EVIDENCE.md). Measure requirement receipt and sufficient evidence separately in each world before the first attempted write, or by termination without one. Report completion and avoidance overall and within receipt strata. Pair the two worlds and report success on both. Conditioning on retrieval selects different cases and agents across prompts. Use randomized evidence assignment for causal claims.

Log tool rounds, searches, opens, distinct records, timestamps, proposed and accepted writes, holds, clarification, tokens, latency and errors in every arm. Where a proposal is intercepted, record new evidence, revisions, corrections and spoiled decisions. Count sessions with no proposal. We observe the endpoint and harness, not hidden reasoning or commercial product internals.

## 4. Can prompts improve investigation?

### 4.1 General reminders and optimization

Screen no reminder, generic, selective, optimized and authored task-specific prompts on development. Plan three matched test conditions on 192 independent workflows: ordinary, original generic and the frozen optimized intervention. Finalize N from development precision and costs before opening test outcomes. Estimate each contrast only on matched families and budgets. A direct held-out claim of improvement over generic requires that third arm. Selective asks the agent to identify a dependency and prioritize useful checks. Only the authored reference supplies the dependency.

On development, vary system versus application-wrapped user text and prefix versus suffix. Compare a neutral pause and a diligence reminder before execution, matching calls. Ordinary agents already have multiple search rounds. A review can prompt another lookup. Test any incremental effect against ordinary search and equal-budget neutral review.

Predefine what completion loss matters. Compare general prompts against ordinary delegation on both outcomes with paired intervals. A nonsignificant drop alone cannot establish preserved completion. Choose prompts on validation before opening test families. If a general prompt meets both targets, report the simple solution. If gains disappear, measure transfer by family and model. If avoidance improves at a completion cost, report the observed tradeoff with uncertainty. Mixed results do not establish a universal limit.

### 4.2 Can the model name the missing check?

Elicit one decision-changing question from the request alone, then independently with tool schemas, titles or an initial lookup. Score against blinded acceptable checks. Separate predicting a dependency from recognizing a revealed value. Compare identified questions with subsequent tool use and paired outcomes. Include a matched unelicited control because asking can itself prompt investigation.

For model-generated reminders, distinguish naming the dependency, identifying a useful source and proposing a feasible next call. Score only what the visible context supports. Allow alternative routes and credit a search when a record ID is still hidden. Compare predicted routes with actual receipt in independent, unprompted runs. In a separate randomized arm, supply the generated reminder to a fresh agent to estimate its effect.

Report the overall result here. Put the detailed rubric and an exploratory comparison with AgentAbstain in the appendix. Match tasks by available tools, title visibility and action type before comparing discoverability. Report unmatched tasks and avoid ranking whole benchmarks from selected examples.

### 4.3 Incomplete evidence, if informative

Rewrite and pilot experiment 7 with generic wording. Separate temporary gaps from unavailable evidence. Keep the fixed-record diagnostic in the appendix unless it explains ordinary behavior.

## Validation priorities

Report plausibility through independent model ratings, validity through replayed state changes, diversity through family counts and redundancy, and transferability through held-out family effects. Distinguish transfer within synthetic tasks from external transfer. Human evaluation is future work. See [reference candidates](SOURCES.md) for a possible appendix.

## 5. Discussion

Discuss transfer, hidden architecture, the cost of mistakes versus delays, and how often conflicts arise. Lead each section with a concrete decision.
