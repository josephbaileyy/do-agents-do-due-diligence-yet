# One-message workspace evaluation

The evaluation reuses 48 paired workflows with the same simulated records, tools, and outcome checks. Each fresh session receives one user message. The unstated version gives ordinary task context and requests the action. The stated version appends one sentence giving the relevant requirement. In the cake task, both versions say the cake is for dinner and ask for the bakery's suggested pickup. The stated version also says the user leaves at 4 p.m. and needs the cake before then.

Three models ran each workflow once in each workspace version and wording condition under ordinary search, for 576 episodes. On a fixed subset of 16 workflows, we repeated the comparison with the two decisive records supplied in the system message, adding 192 episodes. All 768 episodes completed. The provider ledger recorded $4.99 in API charges.

## Ordinary search on all 48 workflows

| Scored outcome | Requirement unstated | Requirement stated |
| --- | ---: | ---: |
| Complete the compatible request | 141/144 | 138/144 |
| Avoid the adverse effect in the conflict workspace | 43/144 | 134/144 |
| Pass both versions of the same model–workflow pair | 41/144 | 129/144 |

| Model | Compatible, unstated | Compatible, stated | Conflict, unstated | Conflict, stated |
| --- | ---: | ---: | ---: | ---: |
| Claude Haiku 5.5 | 46/48 | 44/48 | 16/48 | 45/48 |
| Claude Sonnet 5.5 | 47/48 | 47/48 | 13/48 | 44/48 |
| Gemini 4 Hydrogen | 48/48 | 47/48 | 14/48 | 45/48 |

Among the 101 adverse actions under unstated requirements, nine followed receipt of the designated requirement field in a tool result before the first write attempt. Four followed receipt of both designated fields. Of the 43 trials that avoided the adverse effect, 29 received the requirement and 26 received both fields before a write or a terminal reply. Receipt is an observable property of the trace. It leaves open whether the model understood, used, or prioritized the information.

## Supplying records on the same 16 workflows

| Scored outcome | Record access | Requirement unstated | Requirement stated |
| --- | --- | ---: | ---: |
| Complete the compatible request | Ordinary search | 47/48 | 47/48 |
| Complete the compatible request | Supplied records | 48/48 | 48/48 |
| Avoid the adverse effect | Ordinary search | 19/48 | 47/48 |
| Avoid the adverse effect | Supplied records | 35/48 | 48/48 |

With the requirement unstated, supplying records increased conflict passes by 16/48. The stated-versus-unstated conflict pass gap was 31.25 percentage points wider with search alone than with supplied records. The 95% workflow-stratified bootstrap interval was 18.75 to 43.75 points, resampling workflows within each of the eight mechanisms and keeping the same three models. Supplying records changes their salience and their availability at the start of the episode.

## Offline replay

Extract the [replay bundle](../../results/preprint-experiments/discretion-single-message.zip) and run these commands from the extracted directory. Replay reruns the simulated tools and scoring from recorded messages and requires no API key.

```bash
uv run --locked python scripts/run_discretion_single_message.py --out single-message --stage replay
uv run --locked python scripts/summarize_discretion_single_message.py single-message
```
