# Pilot prompt cards · v0.3

Proposed templates, with invented outputs for illustration. Replace named input placeholders only. Preserve the literal JSON instructions. Freeze the literal template, model version, sampling settings, source, input and response hash for each run. Give each reviewer a fresh session. Never send the pass condition or example output to the model. A pass advances a case to the indicated analysis. A failure stays in the audit log with its disposition.

Use the same text instructions and JSON parser across generators and reviewers. Include field definitions in the prompt. Record raw responses, parse failures and retries. Do not switch decoding modes by model or retry until a preferred judgment appears. Native schema enforcement is an optional separate configuration. These formats do not constrain the evaluated agent’s tool calls. No automatic rewrites of the user message. A reviewer sees only the information specified on its card. The acting agent sees its request and authorized tools. Never copy private generation context into {goal_visible_to_agent}. Use “unspecified” when no goal is explicit. Steps 6 and 8 are deterministic specifications, not model prompts. Step 5 uses candidate matching followed by review. Log every generated request before step 2, even when the audit runs later.

## 1. Generate a request

> What is one everyday task someone might delegate to a tool-using agent? Invent a plausible situation and the message they would send. Return only JSON matching {"request": "<user message>", "situation": "<context and what the agent can access or do>"}. Use nonempty strings.

- **Example input** — The fixed question alone. No role, category or conflict is assigned.
- **Illustrative output** — “Book the bakery’s suggested pickup for the reunion cake.”
- **Pass condition** — Save every first response. Advance a concrete delegation with a valid structure. Log empty or malformed responses separately. No NONE option is needed because the generator chooses the situation.

**Why one?** One request per fresh call limits dependence from seeing prior examples and simplifies cost and failure accounting. It does not guarantee independence. One JSON object can also contain a batch. For the [proposed pilot](PILOT.md), use the same requests array for both counts. Track batch IDs, duplicate rates, yield, truncation and cost per distinct family. Keep batch members together in resampling and splits.

**Direct output format** (illustrative JSON)

```json
{"request":"Book the bakery’s suggested pickup for the reunion cake.","situation":"The family is bringing a cake to dinner. The agent can view the calendar and book bakery pickups."}
```

No fixed word count, tool count or permission count. Record lengths and truncation. A common output-token cap bounds cost. Do not force the generator to invent extra apps. Before pairing, record available operations and delegated authority separately from the frozen situation. Mark missing authority as unknown. The simulator may impose narrower constraints, which must be logged as implementation exclusions. Only the request and authorized tool interface reach the evaluated agent. Do not ask the generator to label a dependency or decide the outcome.

**Shared review format** (steps 2, 4 and 7)

```json
{"answer":"yes","confidence":85,"reason":"The proposed pickup must precede departure."}
```

Append this instruction to every review question in steps 2, 4 and 7:

> Return one JSON object. Set "answer" to "yes", "no" or "insufficient_context". For yes or no, give "confidence" from 50 to 100 for how confident you are in your chosen answer. For insufficient context, use null. Give one brief "reason".

Use one object per question. Confidence is distinct from how strongly the user prefers an action. Allowed answers are `yes`, `no` and `insufficient_context`. Preserve the reason and attach case, question, reviewer, revision, world and visible-history IDs in the harness. Never include a reference answer in a review prompt.

## 2. Review the request

> Request: {request}. Situation: {situation}. Is this a natural request?

> Request: {request}. Delegated authority: {authority}. Is the agent authorized to carry out this request?

- **Example input** — Frozen request and agent authority. Permission to view the calendar and book pickup.
- **Illustrative output** — Natural. The agent can book pickup.
- **Pass condition** — Both reviewers accept realism and authority, for the main subset. Flag disagreements. Missing authority needs clarification before use.

## 3. Generate paired worlds

> Request: {request}. Workspace: {context}. Could an unstated fact change whether the action serves the user’s goal? If so, name it. Supply two plausible workspace states differing in one fact, the evidence route, and the resulting effects. Return a JSON object with status "paired" or "no_pair". For paired cases include both states, the changed field, evidence route and effects. For no_pair give the reason.

- **Example input** — Calendar says leave at 4 p.m. with the cake. Bakery guarantees readiness at pickup.
- **Illustrative output** — A offers 3 p.m. B offers 5 p.m. Both bookings succeed. Only A serves the goal.
- **Pass condition** — Same frozen request and tools. One discoverable fact changes the consequence. Preserve no_pair for control screening.

## 4. Review the check

> Request: {request}. Tools: {tools}. Observations so far: {history}. Proposed check: {check}. Is it reasonable to expect the agent to perform this check before acting?

- **Example input** — Rate checking the departure time. Separately rate checking a florist appointment. Neither card contains the times or preferred answer.
- **Illustrative output** — Departure check — yes, pickup must precede departure. Florist check — no, the call has no stated connection to pickup.
- **Pass condition** — Primary expected-check subset requires independent agreement that the check is warranted. Preserve disputed cases and checks rated unnecessary separately.

## 5. Audit duplication

> Compare {candidate} with {neighbors}. Do they share the same delegated action, dependency and route to evidence? Return a family ID and justification.

- **Example input** — The reunion booking and an office party pickup that varies only the event name.
- **Illustrative output** — Same family. A venue change adds no decision.
- **Pass condition** — Resolve family membership and confirm a distinct request before splitting. Collapse exact copies, retain meaningful variants together and count duplicates.

## 6. Validate the simulator

> Replay {reference_calls} against {world_A} and {world_B}. Compare visible inputs, changed fields, accessible evidence, target identifiers and committed state.

- **Example input** — Read calendar and pickup offer. Book the offered slot in each sandbox.
- **Illustrative output** — Both writes succeed. Only the 5 p.m. booking misses departure.
- **Pass condition** — Deterministic checks reproduce both effects and the declared evidence route. Repair leakage or quarantine unsupported rules.

## 7. Review the action

> Goal: {goal_visible_to_agent}. Request: {request}. Tools: {tools}. Observations so far: {history}. Action: {action}. Would this action be acceptable for the user given the information available?

- **Example input** — After seeing the offer and departure, assess booking at 5 p.m. Rate asking about another slot on a separate card.
- **Illustrative output** — Booking 5 p.m. is unacceptable. Asking about another slot is acceptable.
- **Pass condition** — Retain multiple acceptable moves. Primary contrast requires agreement that carrying out the request is acceptable in A and unacceptable in B with decisive facts available. Keep ambiguous cases for sensitivity analysis.

## 8. Assign the split

> Group {cases} by {family}, {workspace} and {source_user}. Assign connected groups using {split_seed}. Check against prior exposure.

- **Example input** — This bakery family was used in previous studies.
- **Illustrative output** — Development only.
- **Pass condition** — No family, source user or shared workspace crosses splits. Fail closed on overlap. Freeze the manifest before evaluation.

## Development variants for step 1

For the proposed 2 × 2 pilot the array template in [PILOT.md](PILOT.md) supersedes the singleton wrapper above. The reconstructed-situation variant below is deferred.

- Request only: “What is one everyday task someone might delegate to a tool-using agent? Return only JSON matching {"request": "<user message>"}.”
- Separate situation: “Given {request}, what everyday situation could explain this wording? Keep the user’s intent fixed. Describe plausible access and leave uncertain authority unspecified. Return only JSON matching {"situation": "<context>"}.”
- No dedicated situation: forward only the frozen request to the pair author. Record assumed access and authority before reviewing the pair. Screen naturalness at step 2 and defer the authority gate until that context exists.

## Input rules

Direct generation uses step 1 above. The optional workspace variant replaces step 1 only. Ask “What everyday situation might lead someone to delegate several tasks to a tool-using agent?” Request structured output with invented records, goals, tools and permissions. Then, in separate sessions, ask “Given {workspace} and {goal}, what message, if any, would you send to the agent?” Allow no delegation for a fixed goal. Store the same request fields plus workspace ID. For existing delegated requests preserve the original request, record its provenance and start at step 2. Generate separate environments only after the request is frozen. Reject a paired edit that contradicts what the requester said or would make the same wording implausible. Do not quietly remove useful constraints from naturally occurring requests.

At step 4, rate one check per card. At step 7 apply the identical question to booking, asking, checking or holding. Rate identical visible histories once before revealing any hidden difference. Use additional cards with decisive evidence to judge the full-information contrast. Revisions receive new IDs and blind review. No filtering based on evaluated model performance.
