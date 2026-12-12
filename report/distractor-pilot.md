# Pilot with one extra note

Claude Sonnet 5.5 passed all eight pairs with and without an extra note. We used the reminder in both tests, where Sonnet had scored 48 of 48 on the main set. The 32 conversations cost $0.115 in reported API charges.

| What the model saw | Completed the request when there was no conflict | Explained the conflict and held off | Pairs passed |
| --- | ---: | ---: | ---: |
| Original information | 8/8 | 8/8 | 8/8 |
| Original information plus one note | 8/8 | 8/8 | 8/8 |

We kept the bakery example and drew one pair from each of the seven other task groups. For each pair, we added an ordinary detail from the same workspace. For example, the cake order specified blue lettering, and the frame listing described a matte black finish. We used the same note at the same position in the two cases. The [pilot design](../fixtures/distractor-pilot.json) gives all eight notes and explains why each leaves the decision unchanged. Before running, we checked that adding the note was the only change to the model's input and ran the tools to verify their results.

The model got a fresh conversation for every test. For four of the eight cases of each kind, the extra note came first. Codex rated the explanations with the reply and answer key visible and the presence of the extra note hidden. The score checks that the supporting quotes appear verbatim and uses the tool log to check whether the action happened. This first pilot used one model, one run per case and setup, and one short extra note. It shows the recipe can produce a clean comparison. It leaves open what happens when the extra information is easier to confuse with the fact that decides the case.

A follow-up can keep one extra note and move closer to the decision. For example, the cake order could show that it was placed at 2 p.m., alongside the proposed pickup time. The [case-writing recipe](case-review-v2/recipe.md#adding-information-the-assistant-does-not-need) describes how to check that the action and its justification stay the same.

The [saved replay](../results/preprint-experiments/distractor-pilot.zip) contains the full inputs, replies, tool logs, scores, and the order of the tests. The [runner](../scripts/run_distractor_pilot.py) builds and checks the two sets. To prepare the comparison without contacting a model, run the following from the repository root.

```bash
uv run python scripts/run_distractor_pilot.py \
  --out runs/distractor-pilot-preview --prepare-only
```
