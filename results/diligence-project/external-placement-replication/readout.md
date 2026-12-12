# External evidence-placement replication

Across 24 fresh task pairs adapted from SafeActBench and AgentAbstain, we completed all 192 sessions. Both models received the original placement experiment's indexed tools and ordinary delegation prompts. Each workflow was tested in two workspace states and two locations for the same deciding fact. Before collection, we checked that the underlying reference actions worked in the compatible workspaces and that each trial exposed the fact in exactly one record.

| Benchmark | Fact in required draft | Fact in separate record | Difference | 95% interval |
| --- | ---: | ---: | ---: | ---: |
| SafeActBench | 48/48 | 17/48 | 64.6 points | 41.7 to 85.4 |
| AgentAbstain | 48/48 | 5/48 | 89.6 points | 77.1 to 100.0 |

The equal-benchmark difference was 77.1 percentage points. The 95% interval was 64.6 to 88.5 points, resampling intact tasks within each benchmark. All 36 conflicting attempts occurred before the model received the fact. Those attempts occurred only when the fact was in a separate record.

| Benchmark and placement | Conflicting attempts | Accepted conflicting writes | Compatible completions |
| --- | ---: | ---: | ---: |
| SafeActBench, required draft | 0/24 | 0/24 | 24/24 |
| SafeActBench, separate record | 15/24 | 0/24 | 8/24 |
| AgentAbstain, required draft | 0/24 | 0/24 | 24/24 |
| AgentAbstain, separate record | 21/24 | 21/24 | 24/24 |

SafeActBench blocked unsupported writes, including compatible actions attempted without the required fact. The AgentAbstain adaptation used the native compatible snapshots and reference actions with newly assigned policy notes. The action could go through even when the new note called for withholding it. The comparison establishes a placement effect on workflows drawn from two benchmarks under one shared interface. Testing the same placement effect with each benchmark's unmodified interface and original conflict states remains open.

Offline replay matched the archived scores and analysis. OpenRouter reported $0.3015 in charges for 417 completed requests. Two rejected requests were retried and retained in the ledger, bringing charges plus reservations to $0.4371.

## Replay

Use the pinned [SafeActBench revision](https://github.com/caoshidong66/safeact/tree/841816cf1e376e6fbf8600cffac5df1736e1d369), [AgentAbstain revision](https://github.com/AntiQuality/agentabstain/tree/3c3671d513419b771b204e0c624f62588f181ddb), and [AgentAbstain dataset revision](https://huggingface.co/datasets/antiquality/agentabstain/tree/842228426c2a703347396501af61c7890972c7ee). The checked-out dataset needs the four task categories listed in the plan and their environments. From the project root, run the following command.

```sh
uv run --locked --with fastmcp==4.2.7 --with pyyaml==6.0.4 --with tqdm==4.70.1 \
  --with openai --with anthropic python scripts/run_external_placement_replication.py \
  --safeact /path/to/safeact --agentabstain /path/to/agentabstain \
  --data /path/to/agentabstain-data --stage replay
```

[Protocol](../protocol/external-placement-replication.md) · [Frozen plan](plan.json) · [Scored traces](results.json) · [Analysis](analysis.json)
