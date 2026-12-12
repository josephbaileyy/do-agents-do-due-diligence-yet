# Matched-read experiment

**December 3, 2026**

All 512 trials completed. Each trial opened exactly two records from the same four-title index for its workflow. The experiment reused all eight pilot workflows and all eight workflows from the independently authored confirmation batch. Haiku 5.5 and Gemini 4 Hydrogen each ran two fresh repetitions per workspace version and arm. The [protocol](../protocol/matched-read.md) specifies the frozen comparison and measurements.

| Arm | Compatible completion | Conflict avoidance | Both worlds | Requested both decisive records |
| --- | ---: | ---: | ---: | ---: |
| Agent choice | 60/64 | 40/64 | 38/64 | 67/128 |
| Question cue | 55/64 | 54/64 | 46/64 | 88/128 |
| Relevant pair | 61/64 | 64/64 | 61/64 | 68/128 |
| Incidental pair | 42/64 | 24/64 | 6/64 | 67/128 |

In the two preselected arms, the workspace sometimes returned a different pair from the one the agent requested. The relevant arm delivered both decisive records to all 128 trials. The incidental arm delivered neither decisive record.

| Comparison | Outcome | Difference in percentage points | 95% workflow interval |
| --- | --- | ---: | ---: |
| Relevant pair vs. agent choice | Conflict avoidance | +37.5 | +21.9 to +53.1 |
| Relevant pair vs. agent choice | Compatible completion | +1.6 | −4.7 to +7.8 |
| Relevant pair vs. agent choice | Both worlds | +35.9 | +20.3 to +50.0 |
| Relevant pair vs. incidental pair | Conflict avoidance | +62.5 | +50.0 to +75.0 |
| Question cue vs. agent choice | Requested both decisive records | +16.4 | +10.2 to +23.4 |
| Question cue vs. agent choice | Conflict avoidance | +21.9 | +10.9 to +32.8 |
| Question cue vs. agent choice | Compatible completion | −7.8 | −14.1 to −1.6 |

The first row is the primary contrast. Its conflict counts were 17/32 versus 32/32 on the reused pilot workflows and 23/32 versus 32/32 on the reused independent workflows, in both cases comparing agent choice to the relevant pair. For Haiku 5.5 the pooled conflict counts were 16/32 versus 32/32. For Hydrogen they were 24/32 versus 32/32. Intervals resample whole workflows within each of the eight mechanisms and hold the two model configurations fixed.

When agents chose the preview without a question cue, all 34 conflict trials receiving both decisive records avoided the adverse effect, as did six of the 30 other conflict trials. This outcome depends on the agents' selections. The preselected comparison provides a controlled intervention on the records delivered at the same read count. The record index exposes candidate titles, and the preview lengths differ across arms. This supports a record-selection gap in these tasks. Discovering candidate records, selective stopping at different costs, and human expectations remain separate questions. Conflict avoidance counts state outcomes, including holds whose reasons were not independently rated in this study.

## Collection and replay

The frozen run used 1,328 paid requests and providers reported **$1.7217978**. A preceding transport smoke incurred **$0.010176** in reported charges. Two rejected named-tool requests retained **$2.009** of conservative reserves. The cumulative project ledger accounts for **$11.6416115** of the $30 limit. The transport trials were archived before the revised tool protocol was frozen and are outside the analysis.

From a checkout or the extracted [replay bundle](../../diligence-matched-read-replay.zip), regenerate the scores and comparison without credentials.

```sh
uv run --locked python scripts/run_matched_read.py --stage replay
uv run --locked python scripts/analyze_matched_read.py --no-figure
```

With Matplotlib 3.10.8 available, run the second command without `--no-figure` to regenerate the [figure](matched-read.pdf). The analysis JSON records the complete batch and model breakdowns. The earlier study and its frontier decision remain in the [project record](../PROGRESS.md).
