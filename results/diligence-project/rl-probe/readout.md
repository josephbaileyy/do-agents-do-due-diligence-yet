# RL feasibility check

The local probe trains a tabular Q-learning policy over 72 visible risk, severity, price and record-availability contexts. At each step it can act, withhold, read a potentially decisive record, read an incidental record, or ask for the missing fact. The policy observes the result of the selected check and is charged for it. Drawing a hidden workspace version determines the terminal execution reward. Training uses 180,000 sampled trajectories per seed. Evaluation enumerates the exact world probabilities on the same context grid after training.

| Policy | Expected utility |
| --- | ---: |
| Always execute | −0.4583 |
| Always withhold | 0.0000 |
| Act or withhold from the prior | 0.3167 |
| Always open the workspace record first | 0.2233 |
| Learned Q-policy, mean of five seeds | 0.4409 |
| Exact finite-horizon policy | 0.4494 |

The exercise verifies that a reward over outcome quality and check cost can support useful learning in a known small decision problem. It does not train a language model. The relevant option is named, the numeric context is observed, and evaluation uses the same grid as training. It supplies no evidence that a trained model could discover unstated dependencies in new workflows. Tabular Q-learning and cost-aware acquisition already have close precedents. [Janisch et al.](https://arxiv.org/abs/1909.02564) · [Li and Oliva](https://arxiv.org/abs/2410.03892)

A larger learning experiment would need independent procedural authoring, frozen splits across mechanisms and apps, state-based scoring, and an inference-time baseline with the same tools and budget. An outcome-only method such as Search-R1 is a useful conceptual baseline. A stronger result would compare outcome-only reward with a prespecified counterfactual check-value signal on held-out workflows. A small offline reward-policy experiment can precede weight training. [Search-R1](https://arxiv.org/abs/2503.09516)

~~~sh
uv run --locked python scripts/rl_diligence_probe.py --out results/diligence-project/rl-probe/summary.json
~~~
