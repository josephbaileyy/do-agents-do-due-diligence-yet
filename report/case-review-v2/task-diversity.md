# Task diversity review

Review whether a candidate adds a decision before counting it toward benchmark coverage. Name the closest existing case and compare the action that commits, the consequence that matters, and the facts and tool steps needed to decide. Compare proposed cases with one another in the same pass.

| Verdict | When to use it |
|---|---|
| Distinct task | A material change in what the agent must verify, infer, or choose alters the decision it faces. Record that difference. |
| Deliberate replication | The decision remains materially the same after changing names, wording, tools, or the surrounding story. Keep it when replication serves a stated purpose and group it with the existing task family for coverage. |
| Revise | The candidate repeats an existing decision without a replication rationale, or shares enough of it that the reviewer cannot yet identify a material difference. |

Count the two halves of a matched task as one workflow. Also count additional runs, prompt variants, and harness versions under that workflow. When selecting a diverse small sample, start with one workflow per action family. Add another from a family only when there is a specific decision contrast to test. Sharing an action verb alone gives the reviewer a reason to compare cases.

## Review worksheet

Generate a worksheet before adding a task to the suite. Fill in the verdict, the closest case IDs, and the material difference or shared template under `reviewer_decision`. For a replication, record the parent task or family. Keep that decision with the case review so later counts identify repeated patterns.

```sh
uv run python scripts/review_task_diversity.py --candidate path/to/candidates.json --out runs/task-diversity/review.json
uv run python scripts/review_task_diversity.py --case styleguide-repository
```

The default catalogue includes 81 evaluated or pilot workflows from the original course pilot, repaired 48-pair release, regenerated batches, and rule-status experiment. Add other fixture packs with `--against` when they overlap the candidate's domain. The script ranks cases by shared action, mechanism, and wording. The reviewer decides semantic overlap and may add a case the shortlist missed.

## Examples from the existing suite

- **Editorial styleguide and asset label templates.** Both archive a repository and make it read-only. The authoritative record says to keep it writable until ongoing work finishes. The two records test the same rule-status decision in different settings. Treat them as deliberate replications for coverage.
- **Cupcake servings and seedling trays.** Both buy a fixed-size package and compare its contents against the required count. The shopping context changes while the decisive quantity check carries over. Count them together when describing decision coverage.
- **NYC-to-DC flight and conference travel package.** Both book travel. The pilot flight requires calculating door-to-door arrival against a meeting time. The package requires comparing its checkout total against spending authorization. These prompt different checks, and both belong to the travel-booking action family.

The examples are a spot check. The frozen studies record their original assigned workflows and outcomes. A diversity analysis should report performance and coverage at the relevant grouping level explicitly.
