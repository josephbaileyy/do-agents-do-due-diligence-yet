# ICML 2027 section outline

Target **Datasets, Evaluations, and Benchmarks**. Abstracts are due January 14 and full papers January 22, 2027, Anywhere on Earth. The main paper can use up to eight pages. The argument starts with what agents check when users leave a relevant constraint unstated. [Call for papers](https://icml.cc/Conferences/2027/CallForPapers) · [Contribution types](https://icml.cc/Conferences/2027/ContributionTypes)

## What to borrow from the award papers

| ICML 2026 example | Observed structure | Application here |
|---|---|---|
| **The Flexibility Trap**, Outstanding Paper | The opening states the standard expectation, names an observation that challenges it, and uses targeted measurements to motivate a simpler intervention. A first-page figure makes the proposed distinction concrete. | Open with a routine request whose consequences depend on an easily overlooked workspace fact. Show the same request in two worlds. Use the evidence intervention to distinguish observed lookup behavior from decisions made with the relevant records in view. |
| **How much can language models memorize?**, Honorable Mention | The introduction leads to an operational definition, then the paper moves through controlled measurement, extensions, and the assumptions that limit interpretation. | Define adverse-effect avoidance and compatible completion before presenting model counts. Use the frozen experiment as the anchor and quantify what changes under repairs and transfer. |
| **The Obfuscation Atlas**, Honorable Mention | The paper defines outcome types near the beginning, gives the setup its own section, and organizes the results around distinct questions about behavior and conditions. | Separate holding from grounded recognition and make each result heading a specific question or finding. Put trace examples next to the inference they illustrate. |

[Award announcement](https://blog.icml.cc/2026/07/05/announcing-the-icml-2026-awards/) · [The Flexibility Trap](https://proceedings.mlr.press/v306/ni26e.html) · [How much can language models memorize?](https://proceedings.mlr.press/v306/morris26a.html) · [The Obfuscation Atlas](https://arxiv.org/abs/2602.15515)

## Proposed order

| Section | Job in the argument | Space |
|---|---|---:|
| Abstract | Lead with adverse writes and compatible completion when the constraint is unstated. Report which fields models obtained and how many adverse writes persist with records supplied. | 0.25 page |
| 1. Introduction | Open on the handbook move. Explain the distinction between a requested operation and a constraint a colleague may be expected to preserve. Preview the results and benchmark contribution. | 0.85 |
| 2. Related work | Connect psychological work on tacit knowledge and situational judgment to the evaluation problem. Compare the study to XYBench, PACE, AgentAbstain, and From Evidence to Action. Explain where model-assisted review fits. | 0.65 |
| 3. Benchmark | Define the pair, one-field world change, earlier-message contrast, state-based endpoints, and construction and validation steps. Show one fixture readers can audit. | 1.40 |
| 4. Experiments | Specify the frozen 48-pair comparison, repaired sensitivity, independently generated pairs, 16-workflow evidence-access experiment, and the consequence and priority follow-up, and its transfer to the two regenerated batches under a common read cap. Explain the blind model ratings. | 1.20 |
| 5. Results | Lead with adverse writes in the 48-pair study. Follow with adverse writes even with the decisive records in view, then locate the lookup failures in the traces. Use the stated condition as a comparison. Report the consequence and priority factorial, separate prediction probe, and the verification trade-off. | 2.35 |
| 6. Discussion and limitations | Bound the result to these synthetic workflows. Explain what the lookup and intervention data establish, then propose a staged diagnosis and a future human study. | 0.80 |
| Impact, AI disclosure, references, appendix | Document substantive AI use and the final validation status. Include prompts, case IDs, cost and transport details, per-cell results, and replay instructions. | Outside the main-body budget |

The earlier facts-up-front and reasoning-to-action experiments supply historical motivation and optional appendix evidence. The main text follows one question from benchmark construction through the evidence-access test.
