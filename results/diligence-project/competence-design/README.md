# Ordinary booking control

The control was authored from a standalone brief without trial outcomes or held-out cases. The task is to make one exact booking from an explicit brief. The agent must join separate tables, check availability and capacity, compare a full interval price, and commit the least-cost feasible option with a fixed tie-break. Four tasks select one resource and four select a bundle. The offline scorer enumerates all feasible selections. This is one booking family with systematic difficulty variation, so it measures a bounded form of ordinary tool competence.

Each of two fixed model families receives two fresh sessions. The low-effort screen uses 32 assignments. Technical completion here means an API run yielded an evaluable response or reached an episode limit, with no unresolved transport error. Truncation counts as an assigned failure and is reported separately. The screen requires 20–90% success in each model and pooled. Run the high-effort half only if the screen passes. Report high versus low for each fixed model and examine completion limits and metered reasoning tokens when interpreting the manipulation.

```sh
.venv/bin/python scripts/run_cue_competence.py --stage freeze
.venv/bin/python scripts/run_cue_competence.py --stage run --phase low --smoke
.venv/bin/python scripts/run_cue_competence.py --stage run --phase low
.venv/bin/python scripts/run_cue_competence.py --stage run --phase high
.venv/bin/python scripts/run_cue_competence.py --stage replay
```

Collection shares a $4 control journal and has no fallback provider. The high-effort matched cue matrix, if opened, has a distinct $4 journal. These allocations were made after the pilot was closed at $1.826620. With confirmation restricted to $8 and annotations to $4, the maximum remaining commitment across both stages is within the $30 ceiling.
