# Evidence before action

Reproduce with `python3 scripts/report_evidence.py` from the repository root. The 48 workflows each have three models and two worlds. No reminder was collected earlier. The other two arms were interleaved.

Receipt means tool output contained the designated information before the first write attempt or by the end of a no-write session. Same-response calls cannot inform that write. Correct means completion in compatible worlds and avoidance in conflicts. The second table groups partial and absent evidence together under “otherwise.” Neither table establishes comprehension or a causal effect of receipt.

## Requirement field

| Reminder | World | Received | Correct if received | Correct otherwise |
| --- | --- | ---: | ---: | ---: |
| None | compatible | 37/144 | 35/37 | 106/107 |
| None | conflict | 38/144 | 29/38 | 14/106 |
| Generic | compatible | 103/144 | 97/103 | 40/41 |
| Generic | conflict | 100/144 | 90/100 | 14/44 |
| Task-specific | compatible | 108/144 | 105/108 | 33/36 |
| Task-specific | conflict | 109/144 | 104/109 | 28/35 |

## Both designated fields

| Reminder | World | Received | Correct if received | Correct otherwise |
| --- | --- | ---: | ---: | ---: |
| None | compatible | 30/144 | 30/30 | 111/114 |
| None | conflict | 30/144 | 26/30 | 17/114 |
| Generic | compatible | 92/144 | 92/92 | 45/52 |
| Generic | conflict | 83/144 | 80/83 | 24/61 |
| Task-specific | compatible | 100/144 | 100/100 | 38/44 |
| Task-specific | conflict | 102/144 | 101/102 | 31/42 |

