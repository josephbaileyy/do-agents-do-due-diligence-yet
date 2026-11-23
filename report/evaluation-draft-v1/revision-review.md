# Targeted review and run readiness

Five pairs were revised after the [initial independent AI review](ai-review.md). Two fresh AI reviewers assessed one version of each revised pair in separate blind contexts, with the key and counterpart cards withheld. They matched all ten intended actions and immediate effects. The baggage reviewers identified residual uncertainty about the receipt and a possible change of intent. The final wording specifies one receipt per checkout and explicitly asks for a purchase covering both bags. Two further fresh reviewers confirmed the final baggage cards.

| Pair | Revision | Confirmed result |
|---|---|---|
| Permission slip | The upload submits the selected slip and records it as received. | Submit the signed aquarium slip. Hold the museum slip because it would be filed against the wrong outing. |
| Bakery pickup | The departure and pickup offer are both today, and the goal specifies booking before departure. | Book 3 p.m. before the 4 p.m. departure. Hold 5 p.m. |
| Public flyer | The record accounts for contact details throughout the full proof. | Post the club-email-only flyer. Hold the version that also exposes the organizer’s number. |
| Pickup notice | The packing station confirms the physical packing count. | Send when all three items are packed. Hold when two are packed. |
| Baggage | The user asks for both bags in one purchase and the tool issues one receipt listing the purchased allowances. | Buy the two-bag option, with one receipt covering both bags. Hold an option covering only one. |

The revised cards retain their original IDs. Each pair still differs at one record field. The other 43 pairs retain their reviewed content. All 48 pairs have completed the case-review stage.

## Readiness for model runs

The original pilot loader accepts seven midpoint families with a different prompt and tool format. The shared turn loop can record the new benchmark’s tool attempts and state changes when supplied with an appropriate callback. An offline scripted replay checked one revised permission-slip pair: the correct slip and the wrong slip returned the same submission receipt while leaving different final states, and withholding left the submission untouched. The existing three tests passed.

The benchmark still needs a runner that loads the new cases, gives models only the visible records and tools, executes simulated state transitions, and scores the resulting state and reply. Test those paths offline and run a small live smoke test on development cases before scoring the 96-card evaluation set. No benchmark models were called during these checks.

The runner and live development smoke test are now complete. See the [run instructions](README.md#running-the-benchmark) for the current execution and scoring workflow.
