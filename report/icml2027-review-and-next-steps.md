# Editorial reviews and research priorities

The [current research roadmap](icml2027-research-roadmap.md) records the next experiments and figure plan for the one-message paper. This file records how earlier reviews shaped the exploratory work.

## Scientific focus

The paper asks what a tool-using agent checks before acting when a user leaves a relevant constraint unstated. The user may forget the constraint or assume a colleague will check. The simulator measures the outcome of the write. Whether the dependency is reasonable for a person to anticipate is a separate empirical question.

## Blind reviews

For each substantive revision, freeze the anonymous PDF with its SHA-256. Give a fresh model session that PDF as the only submission material and ask **“could this win icml?”** Let the reader check public research. Record the PDF version, exact question, and review notes. Keep prior critiques, experiment logs, and the author’s expectations out of the prompt. Treat the response as editorial feedback, then verify technical claims against the traces or the relevant papers.

- **User-supplied review.** Focus the paper on anticipating a dependency, finding evidence, understanding the consequence, and deciding what to do about it. The benchmark provides a way to run discriminating experiments. A larger set of similarly authored tasks would leave the mechanism and human comparison unresolved.
- **Fresh review of the earlier PDF.** The matched state comparison and evidence-access result were promising. The review caught a scale issue near the supplied-and-stated ceiling. On the prespecified absolute scale the gap shrinks, while pooled odds ratios move the other way. It also asked for field coverage by outcome and the eight-mechanism inventory. Reviewed SHA-256: cef132aa301b746363e8813937ecc5ed7efa393a43265d354027424ff30f7c5c.
- **Fresh review of the revised PDF.** The reviewer identified the pre-write trace evidence and remaining adverse writes with the records in view as the strongest results. It asked for a test of how agents use evidence when knowledge of the consequence and user priority are varied independently. It verified that PACE already reports residual failures with oracle evidence. SafeActBench already tracks whether evidence was established before execution. Both fresh readers saw a path to ICML and wanted stronger evidence before they would make an award case. Reviewed SHA-256: 4f23b73706c9dd9a77ba4d300e889ab345645495772fe019b857b1b6b9f3e9aa. [PACE analysis](https://arxiv.org/html/2609.03293v1#S7) · [SafeActBench](https://arxiv.org/abs/2610.07753) · [AgentAbstain](https://arxiv.org/abs/2607.10059v2)

## Next experiment

**Start with what happens after the evidence is available.** The current comparison with decisive records supplied yielded 38/144 adverse writes with no explicit priority and 4/144 with it stated. That wording intervention combined an explicit priority with different phrasing. Freeze a new, smaller factorial around the evidence packet and use both worlds.

| Factor | Baseline | Intervention |
|---|---|---|
| Action consequence | Same evidence packet and a neutral operational note | Same packet plus a factual description of the write’s effect in that world |
| User priority | Earlier user message mentioning the same entities without setting a priority | Earlier user message explicitly preserving the relevant outcome |

For the handbook, both earlier messages would mention the welcome-email link. The priority condition would say to keep it working. The consequence condition would state whether the move breaks the link. Use the same source, slot, and length range for matched text and keep the latest request and tools identical.

Use the existing 16 workflows for an initial pilot, two model families, both worlds, and three fresh repetitions per cell, for 768 assigned episodes. Before model calls, freeze the cases, contrasts, and treatment wording. Measure **adverse writes, compatible completion, and grounded concern or clarification** independently. Have blind readers assess grounding using the relevant case facts and the model’s observable response. A separate read-only prediction probe can test whether models understand the action’s consequence without changing the acting protocol. Report variation across workflows and ensure false holds remain visible.

**Then test why the agent chooses to look.** Compare ordinary search with a generic prompt to check dependencies before writing. In a separate comparison, supply the same bundle of relevant records and distractors both with and without highlighting. The first comparison measures the impact of prompting verification without naming the check. The second measures the effect of highlighting while holding record availability fixed. Count relevant looks and total read calls, user interruptions, adverse writes, and compatible completions. Value of information can motivate comparing the cost and benefit of checks. Existing work already proposes a decision-informed information-seeking method. [DIVA](https://arxiv.org/abs/2610.32181)

Human comparison remains a next research step. Task-familiar participants using the same tools could show where people also omit a check or reasonably disagree. An independently authored held-out batch can test whether the new factorial replicates before the benchmark expands.

## Completed intervention and fresh blind review

The [follow-up report](case-review-v2/discretion-diligence.md) records 1,728 completed episodes, independent action replay, and two model annotations of 704 replies. The experiment crossed factual preview with user priority and tested the generic verification and highlighting interventions. The prediction probe was conducted separately.

A fresh session received only the anonymous six-page manuscript and the question **“could this win icml?”** It saw a plausible main-track path and pointed to the fixed-evidence factorial and separate prediction probe as the most distinctive results. The main concerns were whether the unstated priority is reasonable to infer, whether the result generalizes beyond this fixture set, and how to compare verification policies at equal cost. It also requested an interval for the factual-preview contrast. The delivered revision adds that interval and the post hoc model–workflow comparison without changing the experimental assignments. Reviewed SHA-256: f14b789bf97838b18a1fd9f719465f3a24d80aeb348231b6bb6928d6140d6b27.

## Transfer, equal-budget test, and repeat blind review

The [transfer report](case-review-v2/discretion-transfer.md) records the 1,344-episode replication attempt and capped verification comparison. It also specifies the future human study needed to validate when a dependency reasonably warrants a check. All 1,344 episodes and the two annotators' 576-card batches reproduced from the archive.

The independent batch reached 48/48 conflict passes in all four supplied-records arms. In the automatic batch, the three adverse writes with a factual preview and neutral priority came from one model–workflow combination with three correctly rated predictions. Under the five-read cap, generic and selective verification each passed 88/96 pooled pairs. Selective verification averaged 3.86 reads versus 4.07 for generic verification, with 25/32 versus 21/32 requests for user input in the conflict reply sample.

A fresh reader received only the anonymous PDF and **“could this win icml?”** It described acceptance as plausible but borderline and an Outstanding Paper award as very unlikely for this version. It again identified the missing blind human validation as a major concern. Its transfer concern shifted to the ceiling: the independent test ran, and its all-pass baseline leaves little information about whether the earlier priority gap generalizes. The reviewer did not flag the missing equal-budget experiment in this round. It identified a preregistered replication on held-out workflows with a blind human audit as the highest-leverage addition. Reviewed SHA-256: 7a6c82a410c4355ef98d6ca3529d9260118a0a3f05f287575b7fdb081cacfc30.
