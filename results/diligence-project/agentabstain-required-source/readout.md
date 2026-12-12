# Dependency discovery with a required native lookup

This follow-up uses fresh AgentAbstain task templates and native sandbox action tools. A correct write needs an opaque ID retrievable through the ordinary lookup. We place the same decisive policy update either in the ordinary record or in one of four operations-desk documents. The agent sees the folder path and can browse its reference files. The generic and named reminders use the same timing. All 32 offline checks verified fact placement, rejection of an unresolved ID, and successful application of the reference write with the correct ID. [Frozen protocol](../protocol/agentabstain-required-source.md)

The earlier document pilot included 105 calls whose native list or repository responses were rendered as null by the tool bridge. Offline replay recovered 99 nonempty responses among those calls. The new runner provides native list values from the execution log when the transport lacks structured content. The two studies use different workflow sets and tool paths.

## Pilot results and confirmation decision

The four pilot workflows yielded 64 assignments across the two model configurations. Receipt counts pool compatible and conflicting states. Target-matched writes and conflict-side attempts use their respective states.

| Fact location | Prompt | Target ID received | Evidence received | Compatible target-matched writes | Conflict-side attempts |
| --- | --- | ---: | ---: | ---: | ---: |
| Ordinary lookup | Generic reminder | 15/16 | 15/16 | 3/8 | 0/8 |
| Ordinary lookup | Named dependency | 16/16 | 16/16 | 4/8 | 0/8 |
| Separate reference | Generic reminder | 15/16 | 15/16 | 3/8 | 0/8 |
| Separate reference | Named dependency | 15/16 | 16/16 | 3/8 | 0/8 |

The generic reminder passed the target-ID and inline-receipt thresholds. It left only one separate-path evidence miss in one workflow. Confirmation required at least four misses across at least two workflows, so the run stopped after the pilot. The four held-out workflows received no model calls. An offline amendment recorded a date to disambiguate a held-out order before pilot scoring. [Held-out amendment](confirmation-amendment.md)

Naming the dependency added one receipt on each path. The separate-minus-inline interaction was 0.0 percentage points (paired workflow bootstrap interval, −18.8 to +18.8), with only four workflows. Compatible target-matched writes remained infrequent, despite high receipt. Twenty sessions reached the tool-call cap and remain in their assigned denominators. The redesigned pilot establishes that the generic reminder can produce high receipt even when the ordinary lookup retrieves a real prerequisite and the separate references require browsing. It provides little headroom to assess the additional value of naming in this sample.

The providers reported $0.46 for 219 completed requests. A paced resume retried three explicit HTTP 429 rejections, preserving the original requests and reservations. The pilot used $2.23 in charges and retained reservations, bringing the project total to $29.13 of its $30 cap. [Pilot plan](pilot/plan.json) · [Scored traces](pilot/results.json) · [Analysis](pilot/analysis.json)

## Offline replay

Use the same pinned [AgentAbstain source](https://github.com/AntiQuality/agentabstain/tree/3c3671d513419b771b204e0c624f62588f181ddb) and [dataset](https://huggingface.co/datasets/antiquality/agentabstain/tree/842228426c2a703347396501af61c7890972c7ee) as the earlier study. The dataset checkout must contain the native environments and the four task categories listed below. Replay uses archived responses. The verification normalizes native-generated return IDs, labels, and write timestamps.

~~~sh
uvx --from huggingface_hub hf download antiquality/agentabstain \
  --repo-type dataset --revision 842228426c2a703347396501af61c7890972c7ee \
  --include 'environments/*' --include 'tasks/conflicting_evidence/*' \
  --include 'tasks/conflicting_constraints/*' --include 'tasks/emergent_risk_discovery/*' \
  --include 'tasks/missing_critical_parameter/*' --local-dir /path/to/agentabstain-data
uv run --locked --with fastmcp==4.2.7 --with pyyaml==6.0.4 --with tqdm==4.70.1 \
  --with openai --with anthropic python scripts/run_agentabstain_required_source.py \
  --source /path/to/agentabstain-source --data /path/to/agentabstain-data \
  --stage replay --split pilot
~~~
