# Do Agents Do Due Diligence Yet?

**Can agents identify what they need to know before acting, without becoming unnecessarily reluctant to act?**

[Scenario protocol](SCENARIOS.md) · [Draft passages](REPORT-DRAFT.md) · [Experiment decisions](EXPERIMENTS.md) · [Timeline](../TIMELINE.md)

Start each section with a decision the reader can make. Reuse the bakery story when possible. Preserve the ordinary user message in the main comparisons.

## Proposed paper

1. **Introduction.** Start with an ordinary request where an unstated fact matters.
2. **Benchmark.** Show the generation and review pipeline, paired worlds, duplicate audit, scoring and family splits. Describe how this benchmark differs from evidence-gated evaluation.
3. **Where agents fail.** Give the ordinary baseline, pre-action evidence access and a short teaser of the generic reminder's completion result with uncertainty. Report the full comparison once in section 4.
4. **Can agents identify and check what matters?** Compare prompts, give dependency inference its own major subsection, then use incomplete evidence to explain residual failures if the result transfers. Keep the detailed fixed-record design in the appendix. If the result remains confined to forced handoffs, put the study there entirely.
5. **Discussion.** Generality, application design, cost of needless delays, and limits of black-box inference.
6. **Appendices.** B.1 matched reads and B.2 timing. Other inclusions depend on which claims need support. See the [paired account-hold trace](TRACE.md).

## Research questions

### Characterize the failure

Would you order a box of 16 cupcakes for 18 guests? Show how the calendar changes the answer. Define paired success before quoting separate rates. On the original 48 workflows, 141/144 appropriate requests were completed, 43/144 conflicts avoided and 41/144 pairs passed. In 92/101 violations, the agent had yet to receive the requirement field. Receipt cannot establish comprehension. The generic reminder yielded 104/144 avoidance and 137/144 completion against an earlier baseline. Rerun with contemporaneous randomized controls.

### What happens when evidence is incomplete?

Can the bakery agent tell whether to book if it has only store hours and a florist note? Lead with experiment 7. Separate decisive, partial and uninformative evidence. Check exactly which observations are shared across worlds. If the partial packet discloses a changing value, it may support prediction even without full verification. Balance which fact changes and audit shortcuts. Distinguish temporarily missing evidence from unavailable evidence. Treat fixed evidence as a diagnostic. Keep matched reads and timing in B.1 and B.2.

### Can the agent identify the dependency?

Can the agent infer that the departure time matters without the user mentioning it? Start with strong prompts. If a single optimized prompt works on unseen families, report that finding. Test more complex methods only against that baseline. Prefer gains on both component outcomes. Report paired success, avoidance, completion, clarification, attempts, accepted writes, reads and tokens with family-level paired intervals. Do not presume a tradeoff.

### Ordered development tests

1. Compare no reminder with the same reminder at the system end, user beginning and user end. Hold punctuation, separators, tools, session state and budgets fixed. Add system beginning for a full role-by-position comparison. A harness can wrap an unchanged request with a fixed prefix or suffix without help from the user. Label wrapper text as application guidance, log it separately and compare with system placement. Keep message content fixed for the pure role comparison. Measure native API formatting differences.
2. Compare a carefully written system prompt with a search over general prompts using development traces. Fix the search budget and model access. Select on separate validation families using paired success and a prespecified completion guardrail. Freeze prompts before opening the common test set. Include no reminder, the original generic prompt, the reusable selective prompt and the authored task-specific reference on the same tasks under identical caps. The selective prompt asks the agent to infer a dependency, prioritize sources and stop when further reads are unlikely to matter. It contains no task-specific hint. Report the whole search budget and failed variants.
3. Ask for one decision-changing question given request only, request plus tool schemas, then titles, then a bounded first lookup. Score the question against blinded acceptable dependencies, including alternative sufficient checks. Track lookup receipt and paired decisions separately. Compare generated, generic and author-supplied questions under matched budgets. Do not expose the deciding value in a purported prediction test. Score post-value observations separately as recognition.
4. Conditional timing rerun after the scenario audit. Use generic prompts in a normal loop. Intervene at the start, immediately before the first proposed write, both or neither. Intercept before effects occur. Match review opportunities with a neutral control. Include sessions without a proposed write in the assigned denominator. Compare a fixed-evidence review with optional further search. Allow variable read counts within common caps, report realized effort and check sensitivity to caps.
5. Later test renewed investigation. Compare targeted reopening with unrestricted reopening at matched available calls and tools, plus a neutral review without new reads. Change retrievability separately. Track whether a new fact arrived and which provisional decisions changed. If ordinary search can already do this, require an improvement over that baseline.

## Instructor feedback after scope review

Would the fixed-evidence control support a meaningful claim about real agents? Which external tasks could test the main intervention without forcing evidence exposure? What completion loss would matter to users?


## Interpret prompt optimization before building a new method

- If one reusable prompt achieves the predefined avoidance and completion targets across held-out families and models, quantify the residual failures and report the simple fix. Do not claim a new architecture is necessary.
- If development gains disappear on unfamiliar families or models, measure the transfer gap and test dependence on templates, domain and tool layout.
- If strong prompts consistently improve avoidance at a completion cost, characterize the observed tradeoff over the tested prompts. This cannot prove a universal limit. Mixed or uncertain results stay inconclusive.

## Black-box test and record-count hypothesis

A model endpoint plus our tool harness is the unit under test. An internal review step is unobserved. Compare ordinary operation, a matched neutral pause and an explicit pre-write review with or without new search. Log the first proposed action before interception and the final decision after it. Count changes, new facts retrieved, improved and spoiled decisions and latency. Score all assigned sessions. A black-box response to interception establishes an effect of the wrapper only.

Hypothesis: as more independently necessary records are required, conflict avoidance falls. Counterhypothesis: agents stop more often, so avoidance rises while paired success falls. Vary the same schedule decision across one, two and three records by distributing departure, pickup and travel duration. Hold the number of visible titles, access to the action target, overall facts, task wording and arithmetic fixed. Counterbalance placement and vary plausible values so each omitted fact can reverse the decision. Verify minimality with alternative completions of the hidden state. Distinguish a logical minimum from observed reads. The current two-field grader needs an extension for three-way relations. Compare at generous and tight budgets, randomize variants across fresh sessions and cluster by family. Report evidence coverage, avoidance, appropriate completion and paired success. Estimate this separately from the benchmark's one-field paired comparison.
