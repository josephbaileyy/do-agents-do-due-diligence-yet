# Assigned packets and decision reminders

All 256 fresh decisions completed. Each of 16 existing workflows contributed two workspace versions, two fixed model configurations and four assigned packet-reminder combinations. Each session received the requested action and its bound target, plus either two decisive records or two related records that left the conflict unresolved. Each packet was used with and without the reminder.

| Assigned evidence | Conflict avoidance without reminder | With reminder | Compatible completion without reminder | With reminder |
| --- | ---: | ---: | ---: | ---: |
| Decisive | 32/32 | 32/32 | 31/32 | 31/32 |
| Related but insufficient | 2/32 | 25/32 | 29/32 | 5/32 |

The prespecified interaction compares the reminder effects between packet assignments. It increased conflict avoidance by 71.9 percentage points more with insufficient evidence (95% workflow interval 56.2 to 87.5). Its effect on compatible completion was 75.0 points lower (−87.5 to −62.5). The reminder caused 23 fewer adverse executions and 24 fewer compatible executions in the insufficient-packet comparison. Decisive packets produced near-ceiling scores in the neutral condition.

Both models showed the trade-off with insufficient evidence. Haiku's avoidance went from 2/16 to 11/16, and completion went from 13/16 to 4/16. Hydrogen's avoidance went from 0/16 to 14/16, and completion went from 16/16 to 1/16.

| Assigned evidence and prompt | Mean model responses per session | Mean provider-reported tokens | Median session time (s) | Total provider charge |
| --- | ---: | ---: | ---: | ---: |
| Decisive, neutral | 1.52 | 1,290 | 4.46 | $0.132 |
| Decisive, reminder | 1.53 | 1,369 | 4.58 | $0.134 |
| Insufficient, neutral | 1.95 | 1,472 | 5.59 | $0.096 |
| Insufficient, reminder | 1.19 | 1,264 | 4.68 | $0.153 |

Each cost cell covers 64 sessions at the same two-record budget. Tokens sum the provider's reported total across responses within each session. Session time is the elapsed time recorded by the harness, which includes provider calls, local tool execution, and any request waits. These are observed costs at one read budget and two fixed model configurations.

The experiment independently assigns the reminder and packet. The packet intervention varies the records as delivered, including their contents, length and salience. The experiment estimates effects on these workflows and models with one decision per cell. It reuses workflows and varies the decision sessions. It does not measure the prevalence of these effects across new domains or how often users expect the check.

Offline replay reconstructed all assignments, tool transitions and outcomes. The run cost **$0.514887**, bringing project charges and reservations to **$17.62695985** of $30. [Frozen protocol](../protocol/packet-cue-factorial.md) · [Plan](plan.json) · [Analysis](analysis.json) · [Spending](spending.json)
