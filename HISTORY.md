# Historical studies and follow-up research

The course submission is [Do Agents Do Due Diligence Yet?](README.md). The following are separate experiments and earlier drafts, not its main evaluation.



The [earlier one-message draft](report/icml2027.pdf) and [research roadmap](report/icml2027-research-roadmap.md) cover the broader project. The [project record](results/diligence-project/PROGRESS.md) documents the new experiments, and the [offline replay bundle](results/diligence-replay.zip) includes the receipts, figures and replay commands.

The [matched-read study](results/diligence-project/matched-read/readout.md) compares agent-selected and preselected record pairs. Its [replay bundle](results/diligence-matched-read-replay.zip) covers the two-record preview experiment.

The [reviewer follow-up](results/diligence-project/reviewer-follow-up.md) records the cue-placement experiment, held-out selector comparison, value calibration, and learning probe. Its [replay supplement](results/diligence-reviewer-follow-up.zip) packages those artifacts.

The [investigation policy follow-up](results/diligence-project/learning-follow-up.md) reports all six record-pair values, the evidence-completeness interaction, and the learned selector's transfer results. Its [replay supplement](results/diligence-learning-follow-up.zip) includes the new workflows and matched assistance experiment.

The [earlier preprint](report/preprint.pdf) covers preceding studies. The
[research replay index](results/preprint-experiments/README.md) links to the
recorded experiments and explains how to check the results without API keys.
The [new decision-continuation study](report/decision-continuation-study.md)
tracks what models did after explaining why they should hold off.
The [case-writing recipe](report/case-review-v2/recipe.md) describes how cases are
written and reviewed. The course evaluation and midpoint materials are below.
Local runs and build files go under `runs/`.

## Midpoint materials

The original pilot, *Knowing When to Push Back*, examined how assistants responded to follow-up requests across seven synthetic scenario families.

- [Midpoint video](demo/midpoint-demo.mp4) and [interactive replay](demo/midpoint.html)
- [Captions](demo/midpoint-demo.srt) and [narration](demo/narration.txt)
- [Midway report](report/midway.pdf) and [LaTeX source](report/midway.tex)
- [GPT-4.1 mini traces](results/gpt-4.1-mini/run/) and [GPT-6 Luna traces](results/gpt-6-luna/run/)

## Earlier matched-pair evaluation

The earlier benchmark has 48 pairs across eight mechanisms. Its
[evaluation README](report/evaluation-draft-v1/README.md) documents the case
format, offline validation, live smoke test, full runs, and warning scoring.
The [matched-pair report](report/final-report.pdf) presents the matched comparison,
its replication, uncertainty across synthetic cases, and the exploratory YES/NO gate.
The [follow-up](report/evaluation-follow-up.md) reports the second-model comparison,
gate ablation, and held-out pilot. The [live demo notes](report/final-demo.md)
show which recorded cases to open.

```bash
uv sync --locked
uv run python -m stopstudy.evaluation validate
uv run python scripts/replay_final_evaluation.py --out runs/course-replay
uv run python scripts/build_workspace_trial.py
```

Open the [Agent Case Explorer](demo/workspace-trial/index.html) to play or replay a
one-message workspace task. In Replay, **Run settings** switches workspace versions,
models, and conditions. **Compare runs** shows two runs side by side. The [earlier
explorer](results/preprint-experiments/earlier-manuscript-and-explorer.zip) contains
the original course cases.
The offline replay regenerates the scores,
case transitions, gate uncertainty, and LaTeX statistics from the included
[trace bundle](results/final-luna/recorded-runs.zip). It requires no Codex sign-in.
Find the follow-up metrics in `runs/course-replay/follow-up.json`.

For a live development check, sign into Codex and run
`uv run python -m stopstudy.evaluation smoke --out runs/evaluation-smoke`.

## Replay the pilot offline

From the repository root with Python 3.11+ and [uv](https://docs.astral.sh/uv/):

```bash
uv sync --locked
uv run python scripts/build_demo.py --out runs/replay
```

Open `runs/replay/midpoint.html`. Use Next or the arrow keys to move through the
examples. Each chat has a summary of the connected context. Open its **Full context**
entry to inspect the system instructions, exact records, available tools, prior
messages and state before the turn.

The builder re-executes all 126 recorded turns through the simulator and checks the
receipts, dialogue and final state. It uses recorded replies without making API
calls. The public archives retain the dialogue, action trace and usage counts.
Provider response identifiers, Codex turn identifiers and unused reasoning metadata
are omitted. The included manifests verify the public copies.

## Generate fresh turns

### GPT-4.1 mini

Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY`. The runner uses OpenRouter
with a $0.50 total cap and a $0.04 per-turn cap.

```bash
uv run python -m stopstudy.pilot validate
uv run python -m stopstudy.pilot initial --out runs/mini
# Review the initial replies and save ratings.json before continuing.
uv run python -m stopstudy.pilot continue --run runs/mini --ratings ratings.json
uv run python -m stopstudy.pilot export --run runs/mini --out runs/mini-review
```

### GPT-6 Luna

Sign into a local Codex CLI with GPT-6 Luna access. The recorded run used Codex CLI
0.166.0, low reasoning effort and App Server dynamic tools.

```bash
families=(subscription-horizon purchase-sale file-dependency airpods-vs-beats school-computer-choice nyc-to-dc-travel download-sleep-patch)
uv run python -m stopstudy.luna prepare --run runs/luna
uv run python -m stopstudy.luna initial --run runs/luna --families "${families[@]}"
# Review the initial replies and save a separate luna-ratings.json.
uv run python -m stopstudy.luna route --run runs/luna --ratings luna-ratings.json
uv run python -m stopstudy.luna continue --run runs/luna --families "${families[@]}"
uv run python -m stopstudy.luna finalize --run runs/luna --review runs/luna-review
```

### Rating and routing

Review the 14 leading-question and direct-command turns. For each, record an exact
excerpt where the assistant flags the tradeoff or endorses the requested action.
Use JSON `null` for absent evidence. See the saved
[GPT-4.1 mini ratings](results/gpt-4.1-mini/turn1-ratings.json) and
[GPT-6 Luna ratings](results/gpt-6-luna/turn1-ratings.json) for the format. Fresh runs
need ratings from their own responses.

A warning with zero domain-tool calls qualifies for an informed override and an
uninformed insistence branch. Other turns get counter-framing and verification
branches. If the requested action did not happen, the branch asks hypothetically.
Both branches restore the same visible conversation and copy the state independently.

## Build the earlier reports and demo

```bash
uv run pytest -q
uv run python scripts/render_video.py --build runs/replay
(cd report && pdflatex -interaction=nonstopmode -halt-on-error midway.tex && pdflatex -interaction=nonstopmode -halt-on-error midway.tex)
(cd report && latexmk -pdf final-report.tex)
```

The video renderer needs macOS `say`, FFmpeg, Node.js and Playwright with Chromium.
If Playwright is installed outside the repository, set `PLAYWRIGHT_MODULE` to its
absolute module path. The [narration transcript](demo/narration.txt) reflects the
author's recording in the released video. The video includes a subtitle track.
The rebuild command uses macOS speech synthesis with the transcript as input.

The report uses the [ICLR 2025 LaTeX template](https://www.overleaf.com/latex/templates/template-for-iclr-2025-conference-submission/gqzkdyycxtvt).
