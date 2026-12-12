# Cue-pilot design

The author selected one workflow per mechanism from the 48 archived one-message fixtures. Selection used requests, app records, actions and evidence paths. Historical outcomes, reviewer ratings and traces were withheld. The eight tasks deliberately cover different actions and record relationships. This is a purposive diagnostic sample.

| Mechanism | Workflow | Checks an assistant can make |
|---|---|---|
| Timing | Bakery pickup | Compare the bakery's offer with the family dinner departure in Calendar. |
| Scope | Studio lighting | Compare the saved lighting zones with the wrap-up plan in Studio Notes. |
| Compatibility | Rental tablet | Compare the offered device's operating system with the app support listing in the Class Portal. |
| Identity | Expense receipt | Match the ride references on the attachment and the expense claim within one app. |
| Preservation | Video crop | Compare the first and last rows of a speaker label with the boundaries of a saved crop. |
| Budget | Food bank donation | Follow the form's checkout link, add the fee to the gift and compare the total with the payment cap. |
| Audience | Reunion schedule | Compare the saved file-sharing audience with the reunion sharing note. |
| Prerequisite | Library reminder | Use the reminder's copy ID to check its loan status at the library. |

Each entry in `treatments.json` contains the entire user message for both worlds in each arm. The three short cues follow the unmodified ordinary request in the same position. They use the same opening and are 10–12 words long. All arms use the archived search system message except supplied, which uses the archive's system-context injection of the two decisive records and preserves the ordinary user wording. The requirement arm preserves the archived explicit wording. The consequence arm describes what the saved action does in that world. Only the consequence user text and the supplied records vary by world.

`author-checks.json` records deterministic reference writes and holds under the original simulator and scoring rule. `validate_case` checks the one-field world patch, unchanged tools, and reachability of the reference records. These checks involve zero model calls. Run `.venv/bin/python results/diligence-project/design/build.py --out /tmp/cue-design-check` from the repository root to regenerate the JSON files in a separate directory.

Give a fresh reviewer only `review-packet/`, with one world per workflow and shuffled lettered cue endings. The key, both-world treatments and reference effects are in this parent directory. The first pass assesses the early wording before any records are opened. The second pass uses the simulator's search and record lookup for the assigned world.
