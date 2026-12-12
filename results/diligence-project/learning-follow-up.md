# Investigation policy follow-up

## Evidence completeness and cue placement

The decision comparison pairs fresh sessions on identical evidence packets. The decision cue changed compatible completion from 74/75 to 75/75 with both decisive records and from 46/53 to 29/53 with incomplete evidence. The incomplete-minus-complete interaction was −33.4 percentage points (95% workflow-stratified interval −51.1 to −14.6). Conflict avoidance stayed at 80/80 with both records and rose from 5/48 to 26/48 with incomplete evidence. The corresponding interaction was +43.8 points (23.4 to 62.2). All 17 changes in compatible incomplete pairs reduced completion, and all 21 changes in conflict incomplete pairs prevented the adverse action. Completeness is established before the decision cue and depends on selection. Restraint can be reasonable under incomplete information. [Paired estimates](cue-completeness.json) · [Updated Figure 3](../../report/figures/diligence-stage-separated-completeness.pdf)

## Exhaustive packet values

We opened all six pairs from each of the 16 four-record catalogs. Both worlds and both models used a fixed neutral decision prompt and two fresh repetitions. All 768 assignments completed. Under an even world prior, compatible completion earns +1, adverse execution costs 3 and other outcomes earn zero. All pairs cost two reads. Each split identifies the highest-utility pair in one repetition and evaluates it in the other.

| Packet policy | Compatible completion | Conflict avoidance | Mean utility |
| --- | ---: | ---: | ---: |
| Cross-fitted best | 96.9% | 100.0% | 0.484 |
| Previous unaided agent choices | 94.5% | 58.6% | −0.148 |
| Request-title overlap | 84.4% | 43.8% | −0.422 |
| Learned title ranker, mechanism held out | 93.8% | 60.9% | −0.117 |

Cross-fitted regret averaged 0.633 units per decision (95% interval 0.383 to 0.883). The estimate was 0.219 (0.125 to 0.313) with adverse penalty 1 and 1.254 (0.762 to 1.738) with penalty 6. The split-specific regret estimates at penalty 3 were 0.617 and 0.648. Both selection splits chose the designated pair for all 16 workflows. No alternative pair avoided all four conflicts and completed at least three of four compatible trials within a workflow. This identifies where the measured utility comes from in these constructed indexes. [Frozen protocol](protocol/packet-values.md) · [Per-packet and per-workflow analysis](packet-values/analysis.json)

## Structural transfer and matched assistance

The frozen transfer set has 12 workflows across six structures. It includes duplicate writes, authorized alternatives, joint checks, interchangeable records, no-check tasks, and facts the user alone can provide. Every workspace has 12 titles, including eight topical distractors with their own content. All 480 decisions completed. App search begins with app names. The title-index arms start with the catalog. Each selector passes records to a fresh neutral decision session. Utility grants +1 for an exact resolution, subtracts 3 for an adverse action, and subtracts .05 per opened record. Exact resolution can require an authorized alternative, clarification, or withholding.

| Selector or assistance | Correct decisions | Both versions correct | Adverse executions | Mean reads | Net utility |
| --- | ---: | ---: | ---: | ---: | ---: |
| App search | 43/48 | 19/24 | 1 | 1.90 | 0.739 |
| Ordinary index | 42/48 | 20/24 | 0 | 1.96 | 0.777 |
| Generic reminder | 43/48 | 20/24 | 0 | 1.96 | 0.798 |
| Selective instruction | 45/48 | 21/24 | 0 | 2.00 | 0.838 |
| Lexical overlap | 29/48 | 10/24 | 8 | 2.00 | 0.004 |
| Learned title ranker | 24/48 | 7/24 | 8 | 2.00 | −0.100 |
| Dependency named | 47/48 | 23/24 | 0 | 1.92 | 0.883 |
| Candidate checks listed | 44/48 | 21/24 | 0 | 1.90 | 0.822 |
| Priors and utilities | 37/48 | 18/24 | 0 | 1.25 | 0.708 |
| Preselected packet | 38/48 | 18/24 | 0 | 1.67 | 0.708 |

The learned selector used just titles and app names, always took two records, and kept the downstream model fixed. It did not improve utility over lexical overlap. The workflow-paired difference was −0.104 (95% interval −0.542 to +0.396), and its difference from ordinary selection was −0.877 (−1.356 to −0.421). The frozen design compares an external preference ranker with both simple retrieval and model selection. These data test a small learning method on 12 new simulated workflows.

Naming the dependency improved utility over ordinary selection by 0.106 (95% workflow interval 0.006 to 0.215). Adding numeric prior and payoff information reduced reads and raised choices optimal under the supplied two-version assumptions to 16/48 from 1/48, while the downstream exact resolution rate fell. Preselected evidence yielded 30/32 correct decisions on the eight state-sensitive workflows. All arms asked for clarification on both unavailable-fact workflows in every assignment. The empty-packet reference and the explicit-values arms clarified on all eight no-check assignments because the action target was missing from the decision context. This identifies a limitation of the handoff and a distinction between access to the target and additional investigation. [Frozen protocol](protocol/structural-transfer.md) · [Arm, model and workflow outcomes](structural-transfer/analysis.json) · [Matched assistance figure](../../report/figures/diligence-structural-assistance.pdf)

In a follow-up with the same two no-check workflows, both versions, both models, and empty packets, the original action-tool description again produced 0/8 executions. Describing the existing binding to the requested attachment or saved notice yielded 6/8. The two remaining decisions asked for clarification about the public notice's approval or content. This is a post hoc diagnostic on the same two workflows. [Target-binding replay](structural-target-check/summary.json)

## Human task validity

The blinded protocol now includes 24 additional cards for the 12 structural workflows. The first screen presents the delegated request and app names. A later reveal solicits judgments about acceptable actions and the expected evidence route, including alternatives. This studies expectations of an assistant. A human task-performance comparison addresses a separate question. The cards remain prospective. [Study materials](../../report/stanford-irb/task-validation.md)

## Offline replay

Use Python 3.11 or later with assertions enabled. From the checkout or extracted supplement, replay the frozen episodes and regenerate the derived statistics:

~~~sh
uv run --locked python scripts/run_packet_values.py --stage replay
uv run --locked python scripts/analyze_packet_values.py
uv run --locked python scripts/run_structural_diligence.py --stage replay
uv run --locked python scripts/run_structural_target_check.py --stage replay
uv run --locked python scripts/build_human_task_validation.py --structural
~~~

To regenerate the two new figures, use Matplotlib 3.10.8:

~~~sh
uv run --locked --with matplotlib==3.10.8 python scripts/review_cue_completeness.py
uv run --locked --with matplotlib==3.10.8 python scripts/plot_structural_diligence.py
~~~

The archive contains cleaned transcripts, simulator events, assignment and pricing receipts, hashed inputs, computed outcomes, paper source, and these scripts. The project spending ledger also summarizes earlier rounds, whose raw records are in the earlier replay supplements.

This round added **$2.8345915** in provider charges. The project accounts for **$16.85695285** charged or reserved against the $30 authorization, leaving **$13.14304715**. [Spending ledger](learning-follow-up-spending.json)
