# Do Agents Do Due Diligence Yet?

**Can agents identify what they need to know before acting, without becoming unnecessarily reluctant to act?**

[Experiment decisions](EXPERIMENTS.md) · [Timeline](../TIMELINE.md) · [Earlier manuscript](../../report/icml2027.tex)

A reminder can improve conflict avoidance in two ways. It can help the agent find something that changes its decision, or it can make the agent less willing to act on exactly the same information. The difference matters to anyone who wants the appropriate requests completed too.

## I. Characterize the failure

Open with the 16 cupcakes and 18 guests. Show the identical request in two worlds. Define success on both worlds before showing the headline rates. On 48 workflows and three models, agents completed 141/144 appropriate requests, avoided 43/144 conflicts and passed 41/144 pairs. In 92/101 conflicting executions the designated requirement had not reached the agent before the first attempt. Trace receipt cannot reveal what the agent inferred.

Figure 1 should show the paired example and failure decomposition. End with the generic reminder. It raised avoidance to 104/144 with 137/144 appropriate completions. Could a change in willingness to act explain some of that improvement?

## II. Establish the mechanism

Figure 2 should put selection-only and decision-only reminders beside the same neutral baseline. In separate sessions a selector chooses records and a decider acts. Change the selector instruction while keeping the decision prompt neutral. Then replay identical records with and without a decision reminder. Show all four arms, including both reminders. State that the intervention changes the prompt at a specific stage in this controlled interface. It does not decompose the original live agent's improvement into causal percentages.

Figure 3 should assign complete or insufficient evidence. With insufficient records, the reminder prevents 23 conflicting actions at the cost of 24 appropriate completions across 32 trials per world. With decisive evidence both rates remain near ceiling. Include the much smaller SafeActBench result alongside this finding. The open question is how much of this effect survives when a further lookup is possible.

## III. Develop and test a transferable intervention

The previous self-generated dependency prompt tied generic checking on avoidance and lost one paired pass. Treat it as a baseline. Test whether changing **when the agent can seek evidence** helps. Give a selector one opportunity to reopen search after a provisional decision identifies an unresolved condition. Hand the resulting evidence to a neutral final decision session. Keep case-specific clues, private reasoning and world labels out of that handoff.

Compare against generic checking, the prior selector, and a matched second lookup opportunity without the targeted instruction. Match maximum reads, model calls and available tools across these comparisons. Include a one-pass ordinary reference separately. Where possible, vary whether the missing fact is actually retrievable. Use new workflow families, freeze prompts on development data, randomize arm order and score both worlds. Check that no visible cue reveals the world before lookup.

Primary endpoint is paired success. Report avoidance, appropriate completion, requests for help, evidence received before first write, attempts, accepted writes, reads and tokens separately. Predefine an acceptable completion loss and a precision target before collection. Resample whole workflow families across arms and models. If gains vanish against the matched control, report the effect of another lookup opportunity. If intervals are wide, leave preservation of completion unresolved.

## Questions for instructor feedback

1. Does separating selection and decision establish a useful mechanism despite the artificial handoff?
2. Would the stronger contribution be the controlled diagnostic or a prospective intervention on ordinary tools?
3. Which external workflows would test transfer without making a mandatory draft reveal the answer?

This is a proposal. No new runs have been performed. Share the outline with the experiment audit after reviewing the scope and identifying a credible source of independent tasks.
