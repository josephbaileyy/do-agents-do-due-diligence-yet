# Agent Case Explorer

Open `index.html` in a browser. To use HTTP, serve the repository root with `python3 -m http.server 8765 --bind 127.0.0.1` and open `/demo/workspace-trial/`. The viewer runs without data collection. Rebuild the archive data with `uv run python scripts/build_workspace_trial.py`.

**Try it** starts with the single recorded user message and lets you inspect the simulated workspace before deciding. **Replay** shows the recorded chat and tool calls immediately.

In Replay, **Run settings** selects the workspace version and wording. **Compare runs** shows a second model or another test of the same model alongside the current run. The address bar records the replay selection and comparison. The Workspace panel shows the system message, available tools, and available records.

**Does showing the records help?** opens with the relevant records displayed in the Workspace panel. Use **Record access** next to the task to switch to workspace search for the same case, wording, and workspace version.

The workspace-search benchmark shows all 48 scenarios. The matched record-access comparison shows all 16 matched scenarios. Both show three recorded models. The cupcake order is the default task. The pass counts come from the complete evaluations. The current-versus-superseded rules comparison also uses one user message.

The Workspace panel separates records supplied up front from records found through tools. Call rows show their inputs and results in labeled fields and retain raw JSON. The bakery replay also describes a missed Calendar check when the agent booked the late pickup without first receiving the departure time. Extending that feature to other cases requires confirming each case's decisive record and distinguishing facts supplied up front from facts the agent still needed to find.

The [earlier explorer and manuscript](../../results/preprint-experiments/earlier-manuscript-and-explorer.zip) are archived together. The [one-message evaluation readout](../../report/case-review-v2/discretion-single-message.md) gives complete counts and replay instructions.
