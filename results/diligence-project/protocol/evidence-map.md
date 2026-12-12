# Evidence map

| Requirement | Primary evidence | Reproduction |
| --- | --- | --- |
| Archived benchmark | baseline/independent-replay.json, archive-reconciliation.json and trial tables | Replay all 768 transcripts from the original archive with scripts/replay_diligence_baseline.py. |
| Pilot selection and blinding | design/README.md, original review packet, review, and adjudication | Regenerate stimuli and check all 16 worlds. The two clarifications are compiled separately from the archived fixtures. |
| Preregistration and smoke | protocol/analysis-plan.md, precollection.json, live-smoke.json and pilot/plan.json | Verify hashes and the two initial assignments by replay. |
| Pilot outcome and diagnostic decision | pilot/summary.json, pilot-analysis/analysis.json and readout.md | Recompute state, pre-write evidence and resampled contrasts from the frozen schedule. |
| Independent workflows and treatment transfer | heldout/design-note.md, diversity.json, blind-review.md, confirmation/plan.json and confirmation-analysis/analysis.json | Validate the blinded author batch, then replay all 192 assigned episodes and the three arms. |
| Meaning and behavior | raw anonymized cards, independent rating files, and summaries under annotations/ | Apply the fixed agreement rule and retain disagreements. Compare this evidence with audited tool receipt and executed state. |
| Effort comparison | competence-design/plan.json, competence/summary.json, capability/plan.json, capability/capability-summary.json and effort-usage.json | Replay the positive-action control and held-out effort comparison. Inspect model-specific changes and token use under the common output cap. |
| Frontier decision | confirmation-analysis/readout.md and protocol/method-comparability.md | Check the diagnostic decision against the frozen rule. The independently authored intervention cases are held in reserve. |
| Cost | spending.json and per-stage attempts/ journals | Add reported costs plus conservative unresolved reserves, excluding archived evaluation and subscription agent work. |
| Paper and artifact | report/icml2027.pdf and results/diligence-replay.zip | Verify the ZIP manifest and run the release's offline replay, then regenerate figures and recompile the paper. |
