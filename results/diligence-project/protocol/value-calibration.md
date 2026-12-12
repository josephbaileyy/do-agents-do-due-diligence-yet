# Explicit decision-value calibration

This small assay tests whether a model changes its first move when the value or cost of a check changes. A dispatch simulation exposes the conflict probability, the consequence of acting in either world, and the cost and availability of checking. Only one question or read is allowed. The current schedule can resolve the conflict when available. A visitor flyer has the same reading cost and carries no information about the conflict. A coordinator can answer at a fixed interruption cost. The probability is disclosed to the model and is an experimental parameter.

Cross four conflict probabilities, two read costs, and record availability. Four model configurations run every combination with two alternative orders. The exact expected payoff for each initial move is computed in the generator using the best available terminal decision after the check. The model supplies its first move. Report choice frequencies, regret, unnecessary checks at zero conflict probability, and choice changes with cost or missing evidence. No policy is trained by this assay.

Cost and utility units are stipulated for this calibration. They provide a decision-theory reference and cannot estimate users' real costs or preferences. Preserve this assay separately from results on routine workspace requests.
