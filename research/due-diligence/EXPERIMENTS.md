# What each experiment buys us

Read rows as study families. Repeated trials, replayed decisions and overlapping workflows are not independent replications. Counts below come from the archived readouts and manuscripts. The proposed ordering supersedes the older roadmap.

## Main argument

| Study | Decision and rationale |
| --- | --- |
| [Single message](../../report/icml2027-single-message-appendix.tex) | Keep. The identical request can warrant opposite actions. Stating the requirement raises avoidance from 43 to 134 of 144, but also changes the objective. Use it as a reference. |
| [Trace audit](../../report/icml2027.tex) | Keep. Of 101 violations, 64 had no lookup in the relevant app, 28 more lacked the field, nine received it, and only four received both records. These are nested counts. |
| [Generic and named reminders](../../results/diligence-project/benchmark-reminders/readout.md) | Keep. Avoidance goes 43 → 104 → 132 out of 144, completion 141 → 137 → 138. The named prompt supplies task knowledge. The baseline was archived. |
| [Assigned evidence](../../results/diligence-project/packet-cue-factorial/readout.md) | Rewrite and provisionally rerun with generic wording. Main text conditional on transfer. Add partial evidence and audit whether missing information is recoverable. Assigning insufficiency removes the selection bias in conditioning on agent-chosen incomplete records. Show both component rates. Near-ceiling decisive performance limits interpretation. |
| [Placement replication](../../results/diligence-project/external-placement-replication/readout.md) | Pending scope review. Tests interface sensitivity. Moving a fact from required draft to optional record changed receipt from 96/96 to 22/96 and conflict attempts from 0/48 to 36/48. Only 21 were accepted. Compatible completions fell from 48/48 to 32/48. The adapted interface tests placement, not reminder transfer. |
| [SafeActBench fixed evidence](../../report/icml2027.tex) | Use as a scope check if discussing transfer. Deterministic evidence scoring separates attempted actions from safe commits. Incomplete-evidence attempts changed only 4/12 to 3/12. Six tasks and shared responses for identical prompts limit precision. |
| [Held-out selector](../../report/icml2027-held-out-prompting.tex) | Development baseline pending scope review. On eight workflows, generic and selective both avoided 15/32. Paired success was 11 vs 10. This motivates a different test. |

## Controls and limits

| Study | Decision and rationale |
| --- | --- |
| [Matched reads](../../results/diligence-project/matched-read/readout.md) | B.1 only. One paragraph. Under equal preview size, relevant versus incidental records yield 61 vs 6 paired passes out of 64. Useful against a read-volume explanation. Keep distinct from fresh neutral decisions at 62 vs 1. |
| [Selection versus decision](../../results/diligence-project/reviewer-follow-up.md) | B.2 only. Conditional generic rerun after auditing the common task set. Selection-only and decision-only produce similar avoidance but an eight-completion difference. Both stages get the highest paired count by one over selection. No superiority claim without a direct paired interval. |
| [Identical-record subgroups](../../report/icml2027-stage-separated-results.tex) | Appendix. Incomplete records show 5/48 → 26/48 avoidance and 46/53 → 29/53 completion. Denominators differ by selection. Assigned evidence is cleaner. |
| [Cue pilot](../../results/diligence-project/pilot-analysis/readout.md), [confirmation](../../results/diligence-project/confirmation-analysis/readout.md), blind scoring and [effort](../../results/diligence-project/PROGRESS.md) | Appendix. Distinguish naming the uncertainty from handing over records. Higher effort alone moved ordinary avoidance 16/32 → 29/32. Report as a competing intervention, with retained errors. Ordinary booking controls do not establish broad capability. |
| [Consequence, priority, salience and warning probes](../../report/icml2027-diligence-results.tex) and [batch transfer](../../report/icml2027-transfer-results.tex) | Appendix together. Predicting an effect separately does not show recognition during execution. The original priority gap shrank on other batches. Five-read generic and selective both passed 88/96 pairs. Savings were only 0.03 reads on independently authored tasks. |
| [Discovery and location correction](../../results/diligence-project/dependency-discovery/readout.md) | Appendix. Authored placement receipt 32/32 vs 13/32, early SafeActBench 24/24 vs 21/24. Retain the corrected location cue disclosure and smaller result. |
| [Native AgentAbstain pilot](../../results/diligence-project/agentabstain-dependency/readout.md) and [required source](../../results/diligence-project/agentabstain-required-source/readout.md) | Report both stopping decisions. Transport failure in the first and poor compatible execution despite high receipt in the second limit generalization. |
| [Read-only judgments and continuation](../../report/decision-continuation-study.md) | Reserve. Some agents acted after correctly explaining why to stop. Different conversation history and tiny samples. Mention if discussing receipt versus reasoning. |
| [Historical pilots and earlier preprint](../../HISTORY.md) | Archive. Follow-up pressure, distractors, authority, app-specific booking, bakery, shopping, survey and workspace pilots motivated the design. They change the task or interface and should not inflate sample size. |
| [Value calibration and RL feasibility](../../results/diligence-project/reviewer-follow-up.md) | Archive. A value estimate or feasibility probe cannot demonstrate a transferable learned policy. |
| [Grounded action](https://github.com/josephbaileyy/do-agents-do-due-diligence-yet/tree/research/grounded-action) | Separate paper. Exhaustive packet values, lexical and learned ranking, target binding, structural assistance, sequential prices, DIVA comparisons and format recovery concern utility and execution prerequisites. Retain the negative learned result if comparing learned selectors. |
