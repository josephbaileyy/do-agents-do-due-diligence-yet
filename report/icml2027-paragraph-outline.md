# ICML 2027 paragraph outline

This develops the [section outline](icml2027-section-outline.md). Each item supplies a topic sentence and identifies the evidence or transition that follows it.

## Abstract

1. **A tool-using assistant may need to check a constraint that the user leaves unstated.** Introduce the matched worlds, report adverse and compatible outcomes with the constraint unstated, then show which requirement fields were received and how many adverse writes persist with records supplied.

## 1. Introduction

1. **Archiving one handbook can preserve a welcome-email link or break it.** Walk through the same action under ID-based and path-based linking. Foreshadow inspecting an ordinary record.
2. **An executable request can leave open what the assistant should preserve while carrying it out.** Introduce the conversational and workspace variables. Define omission as replacing one earlier explicit message with neutral context.
3. **Matched simulated workflows let us measure both acting and holding off.** Explain why changing one saved setting lets the benchmark penalize blanket compliance and blanket caution. Show the result of the 48-pair experiment.
4. **The key follow-up asks how behavior changes when relevant records are supplied.** Preview the factorial and state what is released in the benchmark. Name case generation and independent regeneration as secondary contributions.

## 2. Related work

1. **Research on tacit knowledge asks how people acquire practical expectations that instructions leave out.** Describe Wagner and Sternberg's workplace scenarios. Use Krumm et al. to explain why context manipulations matter for construct validity. Use Wolcott et al. to motivate eliciting what humans considered and searched.
2. **Agent benchmarks already study why a literal request can be a poor guide to what the user wants.** Position XYBench's pragmatic response tasks, PACE's hidden conflicts, AgentAbstain's act-or-hold environments, and From Evidence to Action's pre-execution investigation findings. Identify the specific contribution here as the crossed user-message and evidence manipulation with matched world states.
3. **An executable oracle and a semantic reviewer answer different questions.** Link the oracle to action consequences and the model audit to alternate interpretations and discoverability. State that human behavior remains unmeasured.

## 3. Benchmark

1. **Each workflow pairs an unchanged request and tool menu with two possible saved settings.** Give an inspectable two-world example. Identify the changed field, goal record, and write consequence.
2. **The conversation manipulation changes one earlier user message.** Show both messages for the same example. Explain why the latest request may still contain a cue and why the manipulation includes the authority and salience of an earlier instruction.
3. **The simulator grades the committed effect and preserves the compatible control.** Define conflict avoidance and compatible completion and report the both-world criterion. Explain what a pass can include.
4. **A fixed compiler turns agent-authored records into executable matched pairs.** Cover source preservation, structural validation, blind model review with records, adjudications, and the correction audit. Name the two independently authored eight-workflow batches.

## 4. Experiments

1. **The primary comparison freezes 48 workflows and three model configurations.** Describe one session per cell, 576 assigned episodes, and clustering by workflow. Explain the five-case repair sensitivity and the untouched subset.
2. **The follow-up crosses earlier constraint wording with whether the decisive records appear in initial context.** State stratified sampling, unchanged tools, both worlds, three repeats, the removed simulator fields, and the planned contrast of contrasts.
3. **The blind model audit starts with the neutral conversation and read-only tools.** Describe hidden labels and model identity, distinguish genuine lookup from an authored evidence path, and explain how audit outputs are compared to the oracle without filtering the factorial.

## 5. Results

1. **Agents often produce the adverse effect when the constraint is unstated.** Show that the models still completed most compatible requests. Use the stated comparison and the repair sensitivity as supporting evidence.
2. **Adverse writes persist with the decisive records in view.** Give all four cells and compatible controls. Report the absolute interaction and the pooled odds ratios.
3. **Agents looked up records but rarely received the requirement field before an adverse write.** Show field coverage by outcome. Use the model audit to illustrate alternate readings of the request.
4. **Models can predict an outcome when asked and still execute the adverse write in a separate session.** Report the matched consequence-by-priority cells and the independent prediction probe.
5. **A generic dependency check increases relevant retrieval and also increases friction.** Report adverse writes, compatible completion, reads, and user interruptions. Use the identical-bundle comparison to show the effect of marking the records.
6. **Fresh agent-authored workflows recover the direction of the main contrast.** Report the two independent authoring arms and explain what shared compiler and model settings imply for transfer.

7. **The earlier priority gap does not recur at the independent batch's ceiling.** Report the two author batches separately and note the automatic workflow where the prediction–action mismatch recurs.
8. **Selective verification uses slightly fewer reads at the same pooled pair pass rate.** Report the common five-read limit and requests for user input alongside pass rates.

## 6. Discussion and limitations

1. **The benchmark measures how models use recoverable constraints in small simulated workspaces.** Discuss action availability, synthetic authority, repeated model observations, prompt salience, and what the interventions establish.
2. **A human response-process study would test which checks are reasonable to expect.** Describe a cold-search stage, a complete-record stage, and a short interview about alternate readings. Separate expertise and familiarity from predictability of the write effect.
3. **The equal-budget result bounds the practical benefit.** Compare reads, paired passes, and interruptions, then motivate future tasks that provide room to distinguish verification behavior.

## Back matter

- **Impact.** Describe useful deployment diagnostics and risks of treating any hold or aggregate score as evidence of real-world reliability.
- **AI disclosure.** State substantive use for authoring, reviewing, analysis, implementation, and drafting. Describe actual checks and avoid attributing unperformed verification to the authors.
- **Appendix.** Show selected cases, replay commands, all denominators, judge protocol, uncertainty method, and repair log.
