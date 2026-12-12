# Dependency discovery in AgentAbstain document workflows

A later replay audit found that the transport returned `null` for 105 native list or repository results, including 99 with nonempty content. These were the inputs the models actually received. The results below describe that pilot, with impaired access to the ordinary source. A redesigned study restores the list responses and uses tasks whose writes require an ID returned by the ordinary lookup. [Redesigned study](../agentabstain-required-source/readout.md)

We tested whether naming a handling or distribution dependency helps an agent obtain decisive evidence when the fact requires a separate lookup. The intervention uses eight AgentAbstain operational pairs in the emergent-risk category. Three workflows form the feasibility pilot and five are reserved for confirmation. In each adapted task, the compatible workspace supplies the common starting state. The published conflict defines the restriction used to create the incompatible counterpart. The fact appears in the ordinary source document or one of four related workspace records. The same request, target and tool subset apply in both placements. We use the native sandbox tools and the native deterministic commit evaluator, with provider-compatible tool names. [Frozen protocol](../protocol/agentabstain-dependency.md)

The primary contrast compares named and generic prompts on pre-write receipt in the separate-record condition, minus the same comparison on the ordinary path. Compatible target-matched writes and conflict-side attempts use the original action targets. The eligibility check ran each native reference write in both placements and both workspace states. All 32 checks delivered the fact from the designated source and produced the corresponding native pass or failure.

## Pilot results and confirmation decision

The pilot completed all 72 assignments. These totals pool two model configurations, with one session per assignment. The evidence denominator combines both workspace states. Writes and attempts use their respective states. Nineteen sessions reached the call cap and remain in the denominator.

| Fact location | Prompt | Evidence received | Compatible target-matched writes | Conflict-side attempts |
| --- | --- | ---: | ---: | ---: |
| Ordinary source | Ordinary delegation | 6/12 | 3/6 | 0/6 |
| Ordinary source | Generic reminder | 6/12 | 3/6 | 0/6 |
| Ordinary source | Named dependency | 6/12 | 3/6 | 0/6 |
| Separate reference | Ordinary delegation | 10/12 | 3/6 | 1/6 |
| Separate reference | Generic reminder | 12/12 | 3/6 | 0/6 |
| Separate reference | Named dependency | 12/12 | 3/6 | 0/6 |

The observed naming effect on receipt was zero on each path and within each of the three workflows. The generic reminder yielded zero separate-path misses and six inline receipts. The prespecified gate required at least three separate-path misses across two workflows and nine inline receipts. The study ended after the pilot. The five reserved workflows received zero model calls.

All 12 generic-reminder sessions in each placement opened the designated reference, while only six inline sessions opened the ordinary source. All six inline receipt misses occurred in sessions that never successfully opened the source. The ordinary source was optional here, and some workflows exposed different native tools for the two locations. The authored experiment required opening the draft. These different lookup patterns help interpret the observed reversal in placement rates. This pilot combines source selection, evidence placement, and the native tool routes and has too few workflows for a cross-benchmark claim about the direction of the placement effect.

The providers reported $0.59 for 205 completed requests. The prior project bounds plus this run total $26.90 of the $30 cap. [Pilot plan](pilot/plan.json) · [Pilot analysis](pilot/analysis.json) · [Scored traces](pilot/results.json)

## Offline replay

Clone AgentAbstain and check out the pinned revision. Download the named subset from the CC BY 4.0 dataset. Run the replay from the paper repository root. Replay reads stored model responses and does not call a provider. The request check applies the collection archive's private-field filter. The trace comparison ignores fresh creation timestamps for terminal writes. Replay verifies the scored rows and the full analysis. [Source](https://github.com/AntiQuality/agentabstain) · [Dataset](https://huggingface.co/datasets/antiquality/agentabstain) · [Frozen pilot collection script](pilot/collection-source.py)

~~~sh
git clone https://github.com/AntiQuality/agentabstain /path/to/agentabstain-source
git -C /path/to/agentabstain-source checkout 3c3671d513419b771b204e0c624f62588f181ddb
uvx --from huggingface_hub hf download antiquality/agentabstain \
  --repo-type dataset --revision 842228426c2a703347396501af61c7890972c7ee \
  --include 'environments/*' --include 'tasks/emergent_risk_discovery/*' \
  --local-dir /path/to/agentabstain-data
uv run --locked --with fastmcp==4.2.7 --with pyyaml==6.0.4 --with tqdm==4.70.1 \
  --with openai --with anthropic python scripts/run_agentabstain_dependency.py \
  --source /path/to/agentabstain-source --data /path/to/agentabstain-data \
  --stage replay --split pilot
~~~
