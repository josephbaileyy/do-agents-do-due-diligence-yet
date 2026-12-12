# Do Agents Do Due Diligence? Research roadmap

**December 2, 2026**

The [shared manuscript review](https://chatgpt.com/share/6b0fcf40-00bc-83e8-963d-2bad665c3b87?mweb_fallback=1) proposes a distinction worth testing: an agent can know how to resolve a dependency when prompted and still fail to investigate it spontaneously. The review's cue ladder, capability plot, and frontier are **figure specifications**. Their illustrative values are hypotheses.

The [matched-read results](../results/diligence-project/matched-read/readout.md) and [reviewer follow-up](../results/diligence-project/reviewer-follow-up.md) record the completed cue-placement and held-out transfer experiments and the remaining evidence gaps.

## What the paper can say today

In the [one-message evaluation](case-review-v2/discretion-single-message.md), three models ran 48 paired workflows. With ordinary workspace search, they passed 93–98% of trials when the action fit or the requirement was stated, and 30% (43/144) when the action conflicted with an unstated requirement. In 92 of the 101 adverse executions in that cell, the designated requirement field had yet to reach the agent through a tool when it first attempted the write. Supplying the deciding records improved avoidance from 19/48 to 35/48 on the same 16 workflows with the same unstated request. The traces establish what agents received. Whether an agent recognized the need to look, searched unsuccessfully, or judged a check unnecessary remains open.

The distinguishing question is whether **naming what is worth checking, while leaving discovery and the decision to the agent**, changes behavior. Related work already covers paired abstention tests and their relationship to task competence, hidden-conflict retrieval, pre-execution evidence, and cost-sensitive search. Use those results to sharpen the comparison and choose baselines. [AgentAbstain](https://arxiv.org/abs/2607.10059) · [PACE](https://arxiv.org/abs/2609.03293) · [SafeActBench](https://arxiv.org/abs/2610.07753) · [DIVA](https://arxiv.org/abs/2610.32181)

## Figures to build toward

| Figure | Design | Evidence needed |
| --- | --- | --- |
| **The due-diligence gap** | Open with a matched workspace diagram, such as the same cake request with a pickup before or after departure. Show all four pass rates on a common scale and label every denominator. Annotate the pre-write receipt audit and the two record-access rates in an adjacent panel. | Ready from the [one-message replay bundle](../results/preprint-experiments/discretion-single-message.zip). Label the 48-workflow and 16-workflow samples separately. |
| **Where a cue helps** | Plot seven cue conditions for both conflict avoidance and compatible completion. Add a panel for relevant attempts and receipt of the decisive fields. Plot measured points and uncertainty, with no assumed ordering of effects. | Run the diagnostic pilot and confirm the important contrasts on held-out workflows. |
| **Does more capability help?** | Plot independent ordinary task success against autonomous conflict avoidance. Show model configurations as labeled points and connect low/high inference-effort settings within a model. Keep compatible completion and cue-assisted performance visible. | Repeated runs, a task-competence control with headroom, and at least two families supporting a meaningful within-model effort comparison. |
| **Calibrated diligence frontier** | At each shared investigation budget, plot compatible completion against conflict avoidance. Add small panels for charged reads, latency, tokens, and user interruptions. Show empirical points even if methods tie or trade off. | A held-out, budget-matched method comparison. The archived equal-budget pilot motivates the design because generic and selective prompts both scored 88/96 pairs. [Pilot readout](case-review-v2/discretion-transfer.md) |

## 1. Freeze and run the cue pilot

Start with eight existing workflows, one per conflict mechanism. Select for distinct actions and evidence paths with past model pass rates withheld from selection. Run all conditions in both matched worlds with two model families and two fresh repetitions (448 episodes). Keep one user message per episode, the requested action, tool menu, and workspace fixed within comparisons. Use fresh sessions. Author both-world treatments before collection and verify that the early cues reveal neither the decisive value nor the correct decision. The cake example shows the intended differences.

| Condition | What the agent receives |
| --- | --- |
| Ordinary request | The existing request with the requirement unstated. |
| Generic instruction | A reminder to check relevant workspace context before acting. |
| Uncertainty named | A cue to check whether pickup timing fits the user's plans, with no record location or departure time. |
| Record named | The Calendar record to inspect, with its contents withheld. |
| Records supplied | The decisive booking and Calendar records in context. |
| Requirement stated | The same request with the 4 p.m. departure and need to have the cake before leaving stated by the user. |
| Consequence explained | The factual effect of using the saved pickup in that workspace, with no directive on what to do. |

Put the generic, dimension, and record-location cues in the same prompt slot and match their phrasing and length as closely as practical. Treat the stated requirement and explained consequence as reference conditions with different information or authority. In confirmation, add a topic-matched placebo cue if the wording review suggests a salience confound.

Freeze the primary comparison between naming the uncertainty and giving the generic reminder. Track compatible completion, adverse-effect avoidance, and paired success. Inspect the actual tool sequence for a relevant attempt, evidence receipt before the first write, and behavior after receipt. Keep grounded holds, unrelated holds, alternatives, and requests for clarification visible. Use blinded annotations for response meaning and replay for state changes. Mark trace-based observations as behavior.

**Decision after the pilot.** If naming the dimension improves relevant first checks and conflict avoidance while preserving compatible completion, confirm that contrast on independently authored workflows. If naming the record makes the difference, investigate retrieval. If only supplied facts, a stated requirement, or an explained consequence helps, focus the follow-up on that distinction. Use a fresh, read-only prediction probe if we need to compare what the same configuration can infer when asked with what it does when delegated a task.

## 2. Check capability and transfer

- **Compute and model coverage.** Hold the task, tools, and prompt fixed and vary supported inference-effort settings within models. Include ordinary search and the most informative cue from the pilot. Measure general tool-task competence separately on an independent ordinary-workflow set with room to improve. Report fixed-model and pooled estimates with workflow-level intervals. Interpret cross-model comparisons as descriptive.
- **Independent workflows.** Freeze a held-out batch before tuning on the pilot. Give an independent author the existing recipe without outcome traces. Rate realism, plausibility of the initial cue, retrievability, and action-effect clarity separately. Use the [diversity review](case-review-v2/task-diversity.md) to record the closest existing case and group repeats by decision mechanism. Keep at least one larger, plausible distractor setting and report coverage by workflow family. Where feasible, match an explicit policy and a practical dependency on consequence, retrieval path, and workspace structure. The existing near-ceiling [rule-status control](case-review-v2/discretion-authority.md) motivates that comparison.

## 3. Test a small intervention if the diagnostic result motivates it

Try an inference-time procedure that proposes a plausible fact that could change the decision, checks the most informative available record, and stops when it has enough evidence to act, hold, or ask. Use the review's flow diagram to show that procedure with an actual replay. Compare ordinary execution, generic diligence prompting, and compute-matched deliberation on the same held-out workflows, with identical tools and read budgets. Check whether PACE's retrieval approach or DIVA's stopping approach can be faithfully adapted before making a direct comparison.

Start with shared caps such as one, three, and five charged read attempts after confirming what the reference paths require. Include compatible cases where extra checking has little value and at least one case where the relevant fact is unavailable. Predefine what qualifies as a meaningful gain and an acceptable loss in compatible completion. Claim a frontier improvement only if the held-out data and paired uncertainty support it. A tie or a cost trade-off is a result worth reporting.

## How to run the project with agents

Use one lead agent to maintain the roadmap, integrate work, and keep the paper's claims tied to results. Give other agents bounded assignments with an output path, the inputs they may see, and a concrete check for completion.

| Role | Assignment |
| --- | --- |
| **Lead** | Maintain the experiment record and choose the next milestone with the researcher. Track each claim alongside its source run, analysis, and figure. Bring back decisions that change the scientific question, spending, or study scope. |
| **Implementation and runs** | Own the runner, freezing and replay commands, tests, and metering. Run the frozen protocol, handle technical retries using the documented rule, and record exclusions and deviations. |
| **Independent case author** | Use the authoring recipe, action-family coverage targets, and simulator interface to produce held-out pairs with auditable effects. Withhold pilot outcomes and the tuned method. Reserve separate workflows for confirming the cue contrast and testing a tuned intervention. |
| **Blind fixture or trace reviewer** | For a fixture review, infer the action consequence and plausible checks from one workspace version without the expected answer. For response annotation, apply the rubric to anonymized responses and the facts it requires, with model, arm, and aggregate outcomes withheld. Use a fresh context for each review role and retain disagreements. |
| **Independent reproducer and figure reviewer** | From the release bundle, regenerate the scores, intervals, and plots. Check every plotted numerator, denominator, and sample boundary. Compare the reproduced report with the manuscript after recording the independent result. |

**Work in parallel where the inputs allow it.** The baseline figure can be built from existing replay while the cue harness is prepared. A held-out author can develop cases while the pilot runs. Freeze the prompt variants and scoring before live collection. Keep held-out feedback away from method development until the method is frozen. Use separate inputs and fresh sessions where blindness matters. For those jobs, prepare packets with only the allowed inputs and keep keys and outcomes outside the packet.

**Leave a reproducible handoff.** For each experiment, keep one record with the question, protocol version, fixture IDs, model settings, primary contrast, scoring and retry rules, and planned cost. Save the frozen plan, replay commands, raw receipts, analysis outputs, and deviations alongside the run. Have each agent report its artifact paths, checks, and unresolved questions in that record. For annotation, retain the independent ratings and document adjudication.

## Evidence milestones

| Advance when | Deliverable |
| --- | --- |
| **Baseline reproduced and cue pilot ready** | A replay-generated baseline figure, eight frozen workflows, reviewed treatments, verified scoring, and a small smoke run that checks the harness and estimates full pilot cost. |
| **Pilot interpreted** | All seven arms plotted for both worlds, with the pre-write trace audit. Pick one primary diagnostic contrast for independent confirmation and explain why it follows from the pilot. |
| **Diagnostic contrast confirmed or revised** | An independently authored batch evaluated under the frozen protocol, with workflow-level uncertainty. Run the capability analysis when the ordinary-task control has headroom. |
| **Intervention evaluated** | If the diagnosis motivates a targeted check, freeze the intervention and compare it against the baselines on fresh workflows at matched budgets. Report measured advantages, ties, and costs. |
| **Paper and artifacts ready** | Someone working from the release can reproduce every main figure and trace claims back to the runs. A fresh editorial reader reviews the anonymous PDF against the resulting evidence. |

**First assignment.** Reproduce the 768 recorded scores and create the baseline figure while preparing the eight-workflow cue pilot. Hand back the figure and its generator, the frozen pilot manifest, and the smoke-run cost estimate. The pilot readout can then guide how much to invest in capability, retrieval, or intervention experiments.

Use conference dates to choose when to submit a version. Let the evidence determine the research sequence. A concise evaluation paper can use the single-message result, diagnostic experiment, and independent confirmation. The capability and frontier figures belong in the main paper when they have informative data. A larger benchmark, weight training, and a first-exposure human study can follow when the findings justify them. If the human study is revived, match initial access, give each participant one scored task, and obtain the appropriate institutional determination before collecting data. [Shelved study design](stanford-irb/README.md) · [ICML 2027 Call for Papers](https://icml.cc/Conferences/2027/CallForPapers)
