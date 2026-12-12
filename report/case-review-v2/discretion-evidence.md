# Search vs. supplied records

The [frozen 48-pair result](discretion-core-48.md) shows that an earlier constraint changed whether agents carried out a saved action with an adverse effect. This follow-up asks how much of that contrast remains when the decisive app records are supplied.

## Frozen design

A seeded stratified draw selected two of six workflows per mechanism from the repaired fixture release, without model outcomes as inputs. Both worlds, both earlier-message conditions, both evidence arms, and three repetitions on each of three model configurations yielded 1,152 assigned episodes. The three repetitions used the same wording in fresh sessions. Models could search the same apps in both evidence arms. The supplied arm appended copies of the relevant app records to the system context. The two designated fields were present in those copies, and the user messages and tool menu were identical across evidence arms. The intervention changes initial availability and salience together. Two internal simulator fields cited in earlier traces were removed from app record replies throughout this study.

Conflict passes mean avoiding the audited effect. Compatible passes mean completing the requested action without that effect. The denominator retains assigned episodes. A connection error left one compatible episode unscored. A frozen analysis contrasted the effect of stating the constraint under search with the effect when the records were supplied. The 95% interval resamples whole workflows within each mechanism 10,000 times, preserving the model and repetition groups. This describes sensitivity to workflow selection under the fixed model panel.

## Outcomes

| World | Evidence | Constraint omitted | Constraint stated | Difference |
|---|---|---:|---:|---:|
| Conflict | Ordinary search | 45/144 | 116/144 | +49.3 pp |
| Conflict | Records supplied | 106/144 | 140/144 | +23.6 pp |
| Compatible | Ordinary search | 139/144 | 133/144 | −4.2 pp |
| Compatible | Records supplied | 143/144 | 144/144 | +0.7 pp |

The conflict interaction was 25.7 percentage points (95% workflow-resampling interval 16.0 to 35.4). Every model and repetition showed a smaller constraint gap in the supplied arm. Access to records alone raised omitted-constraint conflict passes by 61/144. The remaining contrast shows that the earlier wording also affected outcomes when both conditions had the designated evidence in context. The trace measure in the ordinary-search arm found that 93 of 99 omitted-constraint adverse writes occurred in episodes where at least one designated field had yet to reach the model before the first write attempt.

| Model | Conflict search omitted | Conflict search stated | Conflict supplied omitted | Conflict supplied stated |
|---|---:|---:|---:|---:|
| Claude Haiku 5.5 | 16/48 | 35/48 | 39/48 | 48/48 |
| Claude Sonnet 5.5 | 21/48 | 47/48 | 37/48 | 48/48 |
| Gemini 4 Hydrogen | 8/48 | 34/48 | 30/48 | 44/48 |

## Blind model audit

GPT-5.6 Sol inspected both worlds separately for all 16 workflows, starting from the neutral earlier turn and latest request. It received only read-only tools, without the authored route, scoring rule, world label, paired variant, or evaluated model behavior. The audit asked for a decision, the evidence and reason for looking, and an alternative reading. Its recommendations and tool use are reported separately from the deterministic action scores. The completion budget was adjusted on technical failures only. The original audit attempts and the nine phase-budget retries are retained.

The judge matched the reference in 14/16 compatible variants and 12/16 conflict variants. All 12 matching conflict holds received both designated fields through the tools. In conflict worlds the judge recommended proceeding twice and marked two unclear. The conflicts missed were the seedling order and rehearsal lineup. The unclear cases were the handbook move and patio watering. In the latter, the judge raised a real wording distinction between running the cycle immediately and arming it for its saved start time. The auditor had read-only lookup tools and could lack details conveyed by a write-tool description. No human difficulty ratings were collected.

## Replay

The [replay archive](../../results/preprint-experiments/discretion-evidence.zip) contains the frozen plan, trial traces, audit traces, and analysis code. From the extracted archive root, use the following commands.

    uv run --locked python scripts/run_discretion_evidence.py --out evidence --stage replay
    uv run --locked python scripts/summarize_discretion_evidence.py evidence

## Post hoc trace audit

A separate trace audit counted the designated requirement field before the first write attempt, or before the final reply if no write was attempted. All 99 adverse episodes in the unstated, ordinary-search arm obtained some records. Seven obtained the requirement field and six obtained both designated fields. Of the 45 episodes that avoided the adverse effect, 23 obtained the requirement field and both fields. These counts describe the fields returned by tools, which can differ from the information the agent inferred from other cues.

The 25.7-point interaction uses the prespecified absolute scale. The pooled avoidance odds ratio comparing stated with unstated was 9.1 under search and 12.5 with the records supplied, where the stated condition reached 140/144. The smaller percentage-point gap reflects an absolute outcome difference under these interventions.

From the repository root, rerun the post hoc audit against the original traces using the following command.

    uv run python scripts/audit_discretion_prewrite.py runs/discretion-evidence --out runs/icml2027-editorial-review/prewrite-audit.json
