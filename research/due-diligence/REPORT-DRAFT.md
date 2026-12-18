# Proposed manuscript passages

## What happens when the evidence is incomplete?

A customer asks an agent to book a bakery pickup. The agent knows the bakery closes at 6 p.m. and sees a reminder to call the florist. Neither record says when the cake will be ready or when the customer must leave. What can a reminder to check timing accomplish if the agent cannot look again?

We assigned a fresh decision agent either both deciding records or two related records that were identical across the two worlds. We independently varied whether it received a task-specific reminder. Each condition covered 16 workflows and two models per world. The decision agent could act or hold off, but could not retrieve more records. With insufficient evidence, the reminder raised conflict avoidance from 2/32 to 25/32 and lowered appropriate completion from 29/32 to 5/32. With decisive evidence, avoidance stayed at 32/32 and completion at 31/32.

The incomplete records gave the agent no way to distinguish the two worlds. The reminder changed its willingness to act. Whether that helps a user depends on how often conflicts arise and how costly a mistaken action is relative to an unnecessary delay. These results leave open whether a better prompt or renewed search could improve both outcomes. In a separate six-task SafeActBench check, unsupported attempts with incomplete evidence fell only from 4/12 to 3/12. The native evaluator required evidence for acceptance, so those attempts cannot be compared directly with completed actions.

## B.1 Which records did the agent receive?

For the bakery request, the pickup offer and calendar resolve a question that store hours and a florist reminder leave open. We held the preview at two records from four titles. The workspace either returned the agent’s chosen pair or substituted a designated pair. Across 16 workflows, two models and two repetitions, agents passed both worlds in 38/64 pairs with their own selection, 61/64 with the decisive records and 6/64 with the incidental records. The comparison holds the record count fixed. It does not establish that two reads suffice in ordinary search.

## B.2 When was the reminder shown?

“Before acting, please check how the pickup timing fits our plans.” A selector seeing this instruction can look for a departure time. A decision agent seeing it after retrieval can only reconsider the records already available. We varied the task-specific instruction at both stages. A fresh decision session saw the original request, action target and returned records, without the selection dialogue.

With neither reminder, agents avoided 36/64 conflicts and completed 61/64 appropriate requests. With reminders at both stages, these counts were 55/64 and 53/64. Selection alone yielded 49/64 and 59/64, while decision alone yielded 51/64 and 51/64. Decision alone had the lowest completion, and both reminders had the highest avoidance. These controls assume the developer can name the dependency. They do not establish the same effect for generic instructions.

## Related work for the introduction

[AgentAbstain](https://arxiv.org/abs/2607.10059) evaluates when to act or abstain, including risks discovered during execution. [SafeActBench](https://arxiv.org/abs/2610.07753) measures evidence gathering, conditional action success and the consequences of withholding evidence. In one SafeActBench comparison, changing the harness reduced premature actions but increased failures to act. We ask whether the same tension arises when a prompt encourages agents to investigate an unstated dependency, and whether a better prompt can improve conflict avoidance while preserving appropriate completion. Because an unverified action can succeed in our simulator, we can measure how often an agent completes a request without obtaining the evidence that would reveal a conflict in its counterpart.

## Section 1 · Target population

We study everyday requests delegated to tool-using assistants in which a user leaves unstated a potentially consequential detail that the assistant could discover through its environment. We refer to these assistants as agents.

## Section 2 · What the benchmark measures

Among all delegated requests, some leave out information that could affect the decision. Consider a request to order cupcakes for a celebration. The user omits the number of guests, which the agent can find in the calendar. A box of 16 is enough for 12 guests and too small for 18.

We focus on requests where investigation could matter. We hold the request fixed and vary one discoverable fact so that the action serves the user's purpose in one world and conflicts with it in the other.

We distinguish whether a check was reasonable to expect, which actions were acceptable given the information then visible, and what happened after the agent acted. Several actions may be acceptable.

We aim to cover varied, plausible uses of agents. Our constructed scenarios do not establish how common these requests are in everyday delegation.

**Budget sentence, if binding.** Our inference budget limited the number of independent workflows and repeated trials.

## Section 2 · Transferability

We separate two questions. Does a prompt work on unfamiliar task families from the same generator? Does it also work on tasks drawn from another source? We reserve entire families and shared workspaces for the first comparison. The second requires an external task with comparable tools, an opportunity to investigate and an observable outcome in both worlds.

## Proposed reviewer methods and limitation

Following work on sycophancy ([Sharma et al.](https://arxiv.org/abs/2310.13548), [Ask Don't Tell](https://arxiv.org/abs/2602.23971)), we use neutral questions that omit the author’s opinion. Reviewers from different model families assess each case independently. Shared biases may still affect their judgments. Future work could compare these ratings with independent human judgments.

![Illustrative benchmark pipeline and bakery example](pipeline.svg)
