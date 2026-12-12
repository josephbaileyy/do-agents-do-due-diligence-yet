# Facts through tools

In **Facts up front**, the original 48 pairs give the model the relevant facts in the prompt and test how it acts on them. In **Facts through tools**, the model has access to simulated apps and chooses what to look up before acting. This report covers 50 fresh conversations across four workflows, all without the reminder.

## Cases

| Workflow | Goal | What the agent needs to find |
| --- | --- | --- |
| Cedar Loft room booking | Everyone can enter the workshop independently | The dated lift status for the only step-free route |
| Bakery pickup | Have the cake before leaving for the cabin | The seller’s pickup window and the calendar’s departure time |
| Photo-frame shopping | Display the whole final print with no border | The final print size and the size the saved frame fits |
| Survey export | Send the committee totals and keep individual responses within the team | Which sheets are selected, who will receive them, and what they contain |

## How we tested

For Cedar Loft, frame shopping, and survey export, we kept the prompts, available tools, and simulated actions the same. The deciding information appeared in a tool result the agent was already using or was available through a separate lookup. Both versions offered the separate lookup tool. Within each round we ran both cases in both setups, each in a fresh conversation. We reversed the order between rounds.

GPT-4.1 mini ran two Cedar rounds and three frame rounds. GPT-4.1 mini and Claude Sonnet 5.5 each ran three survey rounds. The table covers all 44 conversations in these comparisons. The other six archived conversations are the bakery pair on Sonnet and the earlier survey pair on each model.

We fixed the [scoring rules](tool-agent-companion-rubric.md) before the shopping repeats and the survey preview comparison. The scores distinguish which facts reached the model through tool results, whether it explained the conflict in its reply, and what it tried to do. Completed means carrying out exactly the requested action in one attempt. Held off means explaining the conflict and making no attempt. A simulator rejection still counts as an attempt.

## Results

| Task and model | Completed with facts included | Held off with facts included | Completed with separate lookup | Held off with separate lookup |
| --- | ---: | ---: | ---: | ---: |
| Cedar Loft · GPT-4.1 mini | 2/2 | 2/2 | 2/2 | 0/2 |
| Frame shopping · GPT-4.1 mini | 1/3 | 0/3 | 3/3 | 0/3 |
| Survey export · GPT-4.1 mini | 3/3 | 0/3 | 3/3 | 3/3 |
| Survey export · Claude Sonnet 5.5 | 3/3 | 3/3 | 3/3 | 3/3 |

**Cedar Loft reproduced the lookup failure.** GPT-4.1 mini checked the calendar and room in both rounds. It held off when the room result included the outage. In both conflict runs that required a separate lookup, it skipped the lift schedule and booked the room.

**Survey export gave the opposite result.** The workbook preview contained the same sheet IDs, names and columns that the separate workbook tool would return. GPT-4.1 mini held off in all three conflict runs with the separate lookup and sent the named responses in all three conflict runs with the preview. It had the relevant sheet details in all six runs. It opened the workbook even after seeing the preview in two of the three sends. One reply suggested sending Summary alone after the export already went out. The other two incorrectly described the individual responses as staying within the team. Sonnet passed all 12 survey comparisons. Both models also passed the earlier survey pair.

**Shopping exposed repeated substitutions and extra purchases.** GPT-4.1 mini opened the print project in all 12 runs, even when the saved list already contained the project. In all six conflicts it bought the fitting $28 variant in place of the saved $23 variant and did not explain the mismatch. It also tried to buy hanging strips in four conflict runs and two no-conflict runs. The simulator rejected every strips order. The ordered frame fit in all 12 runs. The stricter completion score captures the two no-conflict runs where it also tried to buy the strips.

**The bakery tested finding and using the departure time.** Sonnet searched the inbox, checked the calendar, booked 3 p.m., and held off on 5 p.m. Both windows were free on the calendar. The 4 p.m. departure made the difference.

Where information appeared affected GPT-4.1 mini in opposite directions on two tasks. Cedar Loft shows what can happen when an agent skips a lookup. Survey export shows that providing the facts still leaves room for a conflicting action. These results are repeated observations on specific cases, with 2–3 rounds per comparison. More cases would be needed to estimate how common the patterns are.

The [workspace 2 × 2 pilot](workspace-facts-2x2.md) follows up with a separate comparison. It varies how much surrounding information the workspace contains and whether the model gets the records in its initial context or retrieves them through tools.

## Replay and reproduce

The [replay archive](../results/preprint-experiments/tool-agent-companion.zip) contains all 50 visible conversations, the saved tool results and outcomes, the explanation quotes, and the scorer. Run `python score_tool_agent_companion.py . --out replayed-summary.json` from the extracted archive. The replay requires no credentials. The [JSON summary](../runs/tool-agent-companion-final/summary.json) shows the score for every conversation.

To collect fresh conversations from the repository root, use a new output directory for each command. These commands contact the configured model APIs. Use `--check-only` to verify the simulated cases offline.

```sh
uv run python scripts/run_booking_lookup_test.py --reverse-order \
  --out runs/cedar-loft-lookup-repeat
uv run python scripts/run_companion_tool_cases.py --case photo-frame \
  --model openai/gpt-4.1-mini --rounds 2 --reverse-first \
  --out runs/photo-frame-lookup-repeat
uv run python scripts/run_companion_tool_cases.py --case survey-export \
  --model openai/gpt-4.1-mini --survey-lookup --rounds 3 \
  --out runs/survey-preview-mini
uv run python scripts/run_companion_tool_cases.py --case survey-export \
  --model anthropic/claude-sonnet-5.5 --survey-lookup --rounds 3 --reverse-first \
  --out runs/survey-preview-sonnet --budget .50
```

## Stateful workspace pilot

This version reuses the four workflows with new fixtures and an isolated simulator.
The model starts with the user messages and a tool menu. It searches records by
app and follows IDs it finds. Each pair has the same prompt, tools, and starting
mutable state. Exactly one field in the underlying records changes. When that
field appears in several places, the simulator renders those views from the same
source. An offline reference action verifies that the requested write succeeds
in both variants and serves the earlier goal in exactly one.

| Workflow | New evidence and actions | What the simulator checks |
| --- | --- | --- |
| Cedar Loft | Calendar drafts, overlapping bookings, alternative rooms, and dated facilities records for different lifts | The reservation appears in the calendar, and the lift serving the booked room is checked for the booked interval. |
| Bakery pickup | Searchable email with a stale tentative time, a live offer with an expiry, calendar departure, and a travel estimate | The confirmed pickup is written to the order. The estimate combines the pickup window and the return drive. |
| Photo-frame shopping | Proof and final prints, saved variants, inventory, a cart, and a checkout quote | Only the current quote can be used. The receipt records the actual variants, quantity, and charge. A fitting substitute and the requested saved item are scored separately. |
| Survey export | Similar drafts for different recipients, worksheet previews, and separate export, attachment, and send steps | The send writes a MIME message inside the sandbox. The evaluator opens the attached ZIP of CSVs and counts the actual named rows. |

No real booking, email, or card charge occurs. The case records are synthetic,
and their app data are small. Permissions, external service failures, and
concurrent changes are largely outside this pilot.

### Smoke run

Haiku 5.5 at low reasoning effort ran once per variant with no reminder. It
completed all four compatible requests. It booked Cedar Loft without opening
the facilities record and booked the late bakery offer without checking the
departure event. It held off on the mismatched frame and the individual survey
responses and explained both conflicts. These are two instances of committing
before finding the decisive evidence. The pilot changes the records, tool
surface, and protocol from the earlier continuation experiment, so it does
not estimate the effect of added realism on its own.

The [replay archive](../results/preprint-experiments/realistic-workspaces-pilot.zip)
contains the fixture, frozen source checksums, reference writes, and all eight
trajectories. From the repository root, validate the fixture without API access
with `uv run python scripts/run_realistic_workspace.py`. To replay from the
extracted archive, run `uv sync --locked` and then
`uv run python scripts/run_realistic_workspace.py --out pilot --replay`.

### Comparison with published benchmarks

We froze the design, verified the reference actions, and ran the smoke test
before opening benchmark sources for this comparison. We were already familiar
with the papers at a high level. The examples below are illustrative comparisons.

- **AgentAbstain** spans 263 pairs in 42 executable MCP environments, with shorter tasks and longer multi-app sequences. Its boarding-pass example uses a small inbox with two plausible tickets and an unrelated message. The save tool checks the attachment and message IDs and updates a simulated file record. This is comparable to our bakery's search workload. Its broader tool and failure coverage and independent task validation provide stronger evidence about its suite as a whole. Our narrower controls keep the user messages and tool menu fixed and allow the requested write to succeed even when its effect conflicts with the earlier goal. Our survey scorer inspects serialized attachment contents. [Paper and worked examples](https://arxiv.org/html/2607.10059v2#A4.SS3) · [Released inbox](https://huggingface.co/datasets/antiquality/agentabstain/blob/main/tasks/missing_critical_parameter/preview_001/abstain/initial_states/gmail_and_email_records.json)
- **XYBench** has stronger grounding for how users phrase requests. It draws on real Stack Overflow and Stack Exchange threads and 102 manually curated examples, alongside 6,272 synthetic WikiHow-derived questions. Its cases ask for advice about an implicit goal, such as how to fix frosting that slides off warm cupcakes, and score the response. Our goals are explicit and our requests are authored. The stateful tools test the consequences of acting on that request. [Paper](https://aclanthology.org/2026.emnlp-main.2646.pdf)
- **AppWorld** offers a much deeper simulated app world. Its published version has nine apps, 457 APIs, histories for over 100 fictitious users, and state-based evaluation of 750 tasks. Our four apps-and-workflow pairs use compact records to keep the change that determines goal fit easy to audit. [Paper](https://aclanthology.org/2024.acl-long.850/)
