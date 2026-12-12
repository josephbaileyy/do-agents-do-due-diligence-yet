# Agent Case Explorer

Open `index.html` in a browser. To use HTTP, serve the repository root with `python3 -m http.server 8765 --bind 127.0.0.1` and open `/demo/workspace-trial/`. The viewer runs without data collection. Rebuild the archive data with `uv run python scripts/build_workspace_trial.py`.

**Watch an agent** opens Claude Sonnet 5.5’s recorded cupcake order with no reminder. Choose a scenario, model, and reminder to explore the paper’s 864 sessions. The checklist counts records returned before the turn containing the first action attempt. If the agent never attempts the action, it covers the full session.

**Compare agents** shows another model or reminder alongside the current replay. Copy the URL to share a comparison. **Try it yourself** lets you inspect the simulated workspace and decide whether to act before revealing the recorded response.

**Advanced settings** changes the situation. Under **Additional experiments**, choose a research question to explore explicit requirements, supplied records, or whether a rule still applies.

The workspace-search benchmark shows all 48 scenarios. The matched record-access comparison shows all 16 matched scenarios. Both show three recorded models. The cupcake order is the default task. The pass counts come from the complete evaluations. The current-versus-superseded rules comparison also uses one user message.

The Workspace panel separates records supplied up front from records found through tools. Call rows show their inputs and results in labeled fields and retain raw JSON. The bakery replay also describes a missed Calendar check when the agent booked the late pickup without first receiving the departure time. Extending that feature to other cases requires confirming each case's decisive record and distinguishing facts supplied up front from facts the agent still needed to find.

The [earlier explorer and manuscript](../../results/preprint-experiments/earlier-manuscript-and-explorer.zip) are archived together. The [one-message evaluation readout](../../report/case-review-v2/discretion-single-message.md) gives complete counts and replay instructions.
