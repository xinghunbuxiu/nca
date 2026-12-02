 # NCA-2.0n — Multi-view geometry stress test

## Question

Does the frozen NCA-2.0m two-means/silhouette diagnostic remain reliable when the secondary-view geometry changes, including elongated/skewed/unimodal distributions, density imbalance, partial overlap, and irrelevant high-variance dimensions?

## Frozen protocol

- Eight held-out seeds (65–72) × eight scenarios = 64 cases.
- Keep the NCA-2.0m silhouette threshold fixed at 0.55. No threshold is tuned using NCA-2.0n labels.
- Primary concepts are formed from primary-view numeric observations only.
- Secondary observations are joined by stable observation ID and used only by the existing NCA-2.0m split diagnostic.
- Hidden labels are used only after status decisions to score evaluator-defined mixedness. The density-bimodal pure control deliberately assigns both geometric lobes to one evaluator class.
- Production nca/concepts.py is unchanged.

## Scenarios

1. Pure elongated distribution.
2. Pure skewed distribution.
3. Pure ring-shaped distribution.
4. One evaluator-defined class with two density lobes.
5. Clearly separated two-class mixture.
6. Unequal-density two-class mixture.
7. Partially overlapping two-class mixture.
8. Two-class mixture with four high-variance irrelevant dimensions.

## Metrics

Report false split signals among evaluator-pure clusters, split signals among evaluator-mixed clusters, explicit status counts, concept coverage/unassigned observations, and per-scenario rates. Do not collapse abstention into either correct detection or a negative result.

## Interpretation limits

This is a synthetic stress test of a fixed geometric diagnostic, not semantic understanding. Evaluator-defined class identity is not inferred by the learner. The pure density-bimodal control tests whether geometric multimodality is incorrectly equated with multiple concepts. Results from eight seeds are not a production false-positive calibration. NO_SPLIT_SIGNAL_NOT_PROOF remains mandatory wording. No automatic split/merge or production integration is authorized.

## Run

python -m unittest tests.test_multiview_geometry_stress -v

python -m experiments.evaluate_multiview_geometry_stress
