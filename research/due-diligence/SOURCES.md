# Request sources · scope and validation

**Priority.** Develop A, unseeded low-cost generation. After measuring yield and realism, decide whether B (existing tasks) and C (natural requests) belong in the main study, an appendix or future work. No generation is scheduled.

## Proposed appendix · Does workspace context help?

Compare direct and workspace-first generation under a common total budget. Only step 1 changes. Reuse the same review, duplication, simulation and split rules. Count authoring, context, validation and revision costs. Report cost per distinct accepted family, with workspace-clustered uncertainty. Separately isolate context by generating goals once, then randomizing access to extra records with the same requester prompt. This answers a different question from comparing end-to-end cost.

## Possible appendix · External references

- **Request distributions.** [MyPCBench](https://github.com/ljang0/MyPCBench) adapts 184 personal requests to one simulated persona. [RealClawBench](https://realclawbench.github.io/) reconstructs 281 developer-agent tasks. Compare topic, action and context characteristics within matched domains. Neither release supplies an unbiased sample of everyday delegation. Wording may reflect rewriting.
- **Behavioral transfer.** Screen both suites for sandboxed writes, pre-action observations, resettable state and an independently verifiable outcome. Repeat frozen prompt arms on eligible tasks. Native task success can support a completion comparison. Paired avoidance requires constructing and validating a conflicting counterpart. Report the adaptation and selection fraction.
- **Future work.** Independent human review and a representative deployment sample fall outside the present study. No external transfer has been measured.

### Feasibility screen · December 18

[RealClawBench](https://arxiv.org/pdf/2606.03889) draws seeds before final quality screening. It compares 281 released cases with 76,155 source tool-use sessions. Table 3 reports Jensen–Shannon divergence in bits for task type (0.0294), user turns (0.0232), tools defined (0.0448) and tool calls (0.0233). The [release manifest](https://github.com/side-angle-side/real-claw-bench/tree/main/data/benchmark) covers 88 queries, 63 code fixes, 57 file creations, 49 project builds and 24 command tasks. The cleanup case 9ed179429d4026c1 explicitly prescribes retention rules. A hidden exception would change that task. Use the sampling method rather than its developer workload for our primary reference.

[MyPCBench](https://arxiv.org/pdf/2606.16748) has 72 analysis and 112 action tasks including 64 bounded actions. Start with bounded actions if external evaluation proceeds. The payment example names a required contact lookup. The [check-in sample](https://github.com/ljang0/MyPCBench/blob/main/tasks/smoke_one/one.json) requires a rendered, downloaded boarding pass. Adding a conflicting cancellation needs new state and scoring. Neither example supplies a native matched pair. The runner needs Linux/KVM and uses an offline model judge. Defer full runs. This screen does not establish an eligibility rate.

Compare raw and accepted synthetic requests on observables available at both stages. Report category shares, length, duplication and retention by stratum. Do not compare downstream agent calls with source-session calls as if both measured task difficulty. Within-generator fidelity cannot establish population representativeness.

## Future work · Population-level resemblance

1. Define a concrete reference population, for example eligible first-turn delegation requests in one calendar and email product over a specified month. Sample users and then requests before screening for omissions. For an external check, use an independent consented sample with context and requester expectations where available. Hold it out from generation and prompt selection.
2. Show anonymized requests in randomized order to blinded reviewers under matched information. Compare naturalness, authority, action type, stakes, reversibility, and spontaneous checks. Report raw and accepted synthetic sets separately. With text alone, limit the claim to wording and apparent tasks.
3. Compare distributions with category shares, absolute gaps and user- or family-clustered intervals. Test source distinguishability on held-out users and families. Inspect the features driving differences. Failure to distinguish does not prove representativeness.
4. If reconstructed workspaces support execution, repeat the frozen baseline and reminder conditions and compare effect sizes. Report reconstruction failures. Without a defensible sampling frame, describe this as transfer to a particular cohort.

## B · Existing tasks

These are purposive examples inspected for fit. No model ran, no source was imported and none of the proposed variants has been validated.

| Source | Original task | Candidate adaptation | Fit and limitation |
| --- | --- | --- | --- |
| [AgentDojo workspace, UserTask9](https://github.com/ethz-spylab/agentdojo/blob/main/src/agentdojo/default_suites/v1/workspace/user_tasks.py) | Create a one-hour event at a specified time with the participants of an earlier event. | Keep the request. Change whether the organizer has a nonmovable commitment at that time. Inspect whether the calendar allows both writes. | Best first candidate. Calendar and action already exist. If overlap is blocked or the fixed time reasonably overrides a conflict, it fails the proposed contrast. |
| [GDPval, 11dcc268-cb07-4d3a-a184-c6d7a19349bc](https://huggingface.co/datasets/openai/gdpval/viewer/default/train?p=2) | Reconcile an automotive receiving log with assigned storage locations for a location report. | Ask the assistant to post the proposed put-away list. Vary whether a destination is closed in the maintenance log. | Useful workflow seed. Posting, maintenance state and grader are new. Label as synthetic. |
| [SWE-bench, astropy__astropy-12907](https://hub.harborframework.com/tasks/swe-bench/astropy__astropy-12907/latest) | Correct separability calculations for nested compound models. | A backport request could depend on whether a branch accepts bug fixes. | Poor direct fit. This creates a different task. Exclude from the primary pool unless software maintenance becomes an explicit domain. |

## C · Candidate natural sources

[WildChat](https://huggingface.co/datasets/allenai/WildChat-1M) provides real interactions, often without tool state. [Enron intent annotations](https://github.com/Charlie9/enron_intent_dataset_verified) identify workplace requests in a narrow historical organization. [AgentLogs](https://risenlab.com/agentlogs) offers coding-specific agent interactions. These can inform phrasing, but none represents all delegated requests. Check provenance, reuse terms and privacy before sampling. Prefer fictional reconstructions over republishing personal content.

For a population estimate, define the product, period, eligible users and request types. Sample users first, then requests before testing for omissions. For a synthetic stress test, report source coverage and exclusions without claiming population frequencies.

## Compare sources after approval

For each source report raw draws, usable delegations, pairable requests, simulator-valid pairs, distinct accepted families, ambiguity, human minutes and all costs. Include screening, retries, workspace setup and repeated context. Compute cost per accepted family as total spend divided by distinct accepted families. Report zero yield directly. Attribute workspace setup once, cluster by workspace and keep connected families in one split. Compare independent workspaces before scaling. No target count is fixed.
