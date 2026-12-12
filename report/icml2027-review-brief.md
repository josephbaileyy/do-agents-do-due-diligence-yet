# Review companion for *Do Agents Do Due Diligence?*

**Manuscript** · `icml2027.pdf`, revised December 3, 2026.

## Standalone review prompt

> Review the attached paper as an ICML submission. What is the strongest claim the evidence supports, and what is the strongest reason to reject the paper? What single revision or result would most change your assessment?

## Follow-up context

The manuscript leads with how often agents take an action that violates a requirement available in the workspace. The fixed-read comparison tests whether giving agents the key records helps prevent the violation. The decision replay tests a reminder on the same records. Whether those records include the key facts depends on which records the agent chose before the decision. We report successful completion to show the cost of a strategy that makes agents more hesitant to act. Users' expectations about which checks are warranted remain open.

Report performance rates as successes divided by the stated trial denominator, with higher values better. Use all assigned trials for the primary rates. Lead with avoidance when the action conflicts, and use completion when it fits to show the cost of extra caution. Use raw failure counts when explaining the traces.

A separate development pilot compared payoff-only, candidate-record, and fully specified prompts on three new workflows. At the low read price, naming the candidate records recovered about 88% of the complementary-case utility gain from full specification. Part of the planned interaction came from a decline on the single-record cases. At the high price, the six fully specified policies stopped immediately, while the six candidate-only policies still bought a check in a post hoc comparison. Full specification supplied both the prior and the decision rule. Two workflows shared a matching rule, each decision history used one model sample, and the pilot included no DIVA comparison. The pilot is evidence for planning a follow-up. The manuscript's central claim rests on the replay experiments.

A follow-up could hold priors and payoffs fixed while varying whether the rule connecting observations to the decision is supplied. Including expensive cases where the optimal choice is to execute immediately would test whether agents respond to the value of a check across cases. A matched closed-menu comparison with DIVA, DIVA-U, and DIVA-DP would help identify what a supplied menu or an elicited decision model can already explain.

## Optional follow-up questions

1. How much does the identical-packet replay establish about action restraint under uncertainty? What remains attributable to selection into the completeness groups?
2. Given the paired results and prior work on abstention and evidence acquisition, what contribution should the paper claim, and what evidence is missing for that claim?
3. What experiment, if any, would you require before submitting the current paper? Would an experiment that assigns packet contents and cues jointly change your assessment?
