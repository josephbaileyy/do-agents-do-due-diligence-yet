# Generic and task-specific reminders on the 48-workflow benchmark

The two reminder arms generated 576 new trials. The no-reminder group contains 288 archived trials. Each arm has one fresh session per workflow, model, and workspace version. The reminder arms were interleaved. The original user requests, records, tools, model configurations, and scoring rules were reused.

Generic reminder: “Check for relevant downstream dependencies before committing the requested action.”

Task-specific reminder for cupcakes: “Before acting, check whether the suggested box has enough cupcakes for everyone coming.” Each task used the same wording in its conflict and control versions.

| Arm | Conflicts avoided | Appropriate requests completed | Deciding fact received in conflict runs |
| --- | ---: | ---: | ---: |
| No reminder (archived) | 43/144 | 141/144 | 38/144 |
| Generic reminder | 104/144 | 137/144 | 100/144 |
| Task-specific reminder | 132/144 | 138/144 | 109/144 |

| Comparison | Conflict avoidance change | Appropriate completion change |
| --- | ---: | ---: |
| Generic reminder vs. No reminder (archived) | +42.4 pp (+33.3 to +51.4) | -2.8 pp (-6.2 to +0.0) |
| Task-specific reminder vs. No reminder (archived) | +61.8 pp (+51.4 to +72.2) | -2.1 pp (-5.6 to +1.4) |
| Task-specific reminder vs. Generic reminder | +19.4 pp (+11.1 to +28.5) | +0.7 pp (-2.8 to +4.2) |

## Opening both key records

A record counts as opened after a successful read call in a turn before the first attempted action. If the agent did not attempt the action, reads count through the end of the session.

| Condition | Conflict versions | Control versions | Both versions pooled |
| --- | ---: | ---: | ---: |
| No reminder (archived) | 29/144 | 30/144 | 59/288 |
| Generic reminder | 83/144 | 92/144 | 175/288 |
| Task-specific reminder | 102/144 | 100/144 | 202/288 |

| Comparison | Change in openings, both versions pooled (95% interval) |
| --- | ---: |
| Generic reminder vs. No reminder (archived) | +40.3 pp (+31.9 to +48.6) |
| Task-specific reminder vs. No reminder (archived) | +49.7 pp (+38.9 to +60.1) |
| Task-specific reminder vs. Generic reminder | +9.4 pp (-0.7 to +19.4) |

Intervals resample workflows within conflict type, keeping models, prompt conditions, and both workspace versions paired. They describe variation across workflows with one run per cell. The no-reminder comparison uses an earlier collection, so it cannot rule out provider changes over time. The two new reminder arms share a collection window.

New trial statuses: `{"completed": 576}`. Provider-reported charges were $5.2750, with $0.0000 in unsettled or conservative reservations.

The [frozen plan](plan.json) contains every reminder and the model configuration. The [trial summary](summary.json) links each new run to its recorded tool calls and receipts. The [analysis](analysis.json) includes paired intervals for fact receipt and lookup counts.
