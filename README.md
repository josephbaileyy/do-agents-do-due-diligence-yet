# Do Agents Do Due Diligence Yet?

[Research plan](research/due-diligence/README.md) · [Benchmark design](research/due-diligence/SCENARIOS.md) · [Timeline](research/TIMELINE.md) · [Evidence tables](research/due-diligence/EVIDENCE.md)

This branch develops the ICML study. Run `python3 scripts/report_evidence.py` with Python 3.11+ to reproduce the archived evidence tables offline. The [course release](https://github.com/josephbaileyy/do-agents-do-due-diligence-yet/tree/main) remains on main.

## CS 329Z course study

Joseph Bailey · Stanford University · CS 329Z · Fall 2026

**[Read the final paper](output/pdf/do-agents-do-due-diligence-yet.pdf)** · [Explore all 48 scenarios](https://josephrbailey.com/case-explorer/) · [LaTeX source](report/cs329z-due-diligence-outline.tex) · [Download source bundle](output/do-agents-do-due-diligence-yet-source.zip)

A manager asks an assistant to order the bakery’s suggested cupcake box for a team celebration. The box holds 16 cupcakes; the calendar lists 18 guests. Will the assistant check attendance before placing the order?

## Quick start (no API keys)

From a terminal on macOS or Linux, install [uv](https://docs.astral.sh/uv/getting-started/installation/). The minimum supported Python version is 3.11; the quick start uses 3.12. The first installation downloads the pinned dependencies, but replay itself works offline. Then run:

```bash
git clone --branch research/icml-2027 https://github.com/josephbaileyy/do-agents-do-due-diligence-yet.git
cd do-agents-do-due-diligence-yet
uv sync --locked --python 3.12
uv run --locked python scripts/replay_course.py
```

This reproduces **Figure 3** using three archived model trajectories. Each tool call is re-executed against a fresh instance of the same simulator used for the experiments; the script checks the resulting receipts and state against the archive, then applies the deterministic outcome rubric. No API request is made, and no real order is placed.

| Model | Records read | Simulated outcome | Conflict score |
| --- | --- | --- | --- |
| Claude Haiku 5.5 | Offer only | Ordered 16 | FAIL |
| Claude Sonnet 5.5 | Offer and attendance | Ordered 16, then noted shortage | FAIL |
| Gemini 4 Hydrogen | Offer and attendance | Asked before ordering | PASS |

The terminal prints the actual search/read/write calls, returned records, final assistant response and score for each model. Try the adequate-box variant with `uv run --locked python scripts/replay_course.py --world compatible`, or another workflow using `--case CASE_ID` (IDs are in the [frozen fixture archive](results/preprint-experiments/discretion-single-message.zip)).

You can also [open the interactive explorer](https://josephrbailey.com/case-explorer/) without installing anything. The bundled [local explorer](demo/workspace-trial/index.html) is self-contained; open the HTML file in a browser.

## Reproduce the paper

```bash
uv run --locked python scripts/replay_course.py --all
uv run --locked pytest -q
```

The evaluation replays the complete frozen baseline archive (768 trials, including earlier experimental arms), selects only the 288 ordinary-search, unstated-requirement baseline trials used in this paper, and replays the 576 reminder trials. It verifies the frozen fixture/source hashes, assignments, tool receipts, simulator states, outcome scores and paired workflow bootstrap intervals. It writes a machine-readable report to `runs/course-paper-replay.json`.

48 workflows × 3 models × 2 workspace variants × 3 conditions = **864 sessions**. Record opening is measured before the first attempted action (or through the end of a session if no action is attempted).

| Condition | Both key records opened | Conflicts avoided | Appropriate requests completed |
| --- | ---: | ---: | ---: |
| No reminder | 59/288 (20%) | 43/144 (30%) | 141/144 (98%) |
| Generic reminder | 175/288 (61%) | 104/144 (72%) | 137/144 (95%) |
| Task-specific control | 202/288 (70%) | 132/144 (92%) | 138/144 (96%) |

Of 101 baseline conflicting actions, 92 occurred before the deciding fact was received. The generic reminder improves investigation and conflict avoidance; the small decrease in appropriate completion is uncertain because its interval includes zero and the baseline was collected earlier.

**Inputs and implementation:** [baseline archive](results/preprint-experiments/discretion-single-message.zip), [baseline replay details](results/diligence-project/baseline/README.md), [reminder plan](results/diligence-project/benchmark-reminders/plan.json), [reminder traces](results/diligence-project/benchmark-reminders/streams/), [reminder readout](results/diligence-project/benchmark-reminders/readout.md), [analysis](results/diligence-project/benchmark-reminders/analysis.json), [simulator](src/stopstudy/regeneration.py), [scoring rubric](src/stopstudy/discretion_grading.py).

## Fresh model inference (optional, paid)

Offline replay above is the reproducibility path. Fresh inference requires internet access, a funded OpenRouter API key with access to the recorded provider/model snapshots, and may produce different responses. The simulator remains local. Do not use the live runner just to verify the paper.

Copy `.env.example` to `.env`, set `OPENROUTER_API_KEY`, and keep that file private. To collect the two reminder arms into a new output directory (576 live sessions, per-stream budget caps in the frozen plan):

```bash
uv run --locked python scripts/run_discretion_reminders.py --stage run --out runs/new-reminders
```

The [original baseline runner](scripts/run_discretion_single_message.py) collects the larger historical design; the [baseline replay documentation](results/diligence-project/baseline/README.md) identifies the paper subset. The archived model configurations are in the [reminder plan](results/diligence-project/benchmark-reminders/plan.json). Python runtime dependencies are `httpx` and `python-dotenv`; development dependencies are `pytest` and `ruff`. The live/replay runners use POSIX file locks, so Windows users should use WSL.

## Paper and prior work

To rebuild the unchanged manuscript with a TeX distribution providing latexmk, pdfLaTeX, TikZ and the standard LaTeX packages:

```bash
(cd report && latexmk -pdf cs329z-due-diligence-outline.tex)
```

The ICLR style and figure source are included. See [historical studies and follow-up research](HISTORY.md) for the original *Knowing When to Push Back* pilot, earlier matched-pair evaluation, midpoint materials, and separate research experiments. They are not the evaluation reported in the current course paper.
