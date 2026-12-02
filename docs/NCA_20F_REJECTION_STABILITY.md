# NCA-2.0f: stability of UNKNOWN rejection calibration

## Question

NCA-2.0e compared three rejection policies, but a policy can look useful while its fitted threshold changes substantially with small changes in training data. This phase asks whether training-only rejection calibration is stable across sample size, observation noise, and group imbalance.

## Design

- Five fixed seeds: 17, 29, 43, 61, 79.
- Conditions: 12/12/12, 24/24/24, and 36/36/36 samples per group; medium-size groups with higher training noise; and imbalanced 36/18/9 groups.
- Compare fixed distance, per-concept local density, and absolute prototype-margin rejection.
- Record calibration threshold ranges across seeds, known-sample coverage, OOD acceptance, selective accuracy, discovered concept counts, and supports.
- The evaluator uses the learner's own discovered partition. Hidden synthetic group IDs are used only after fitting to score assignments.
- No production learner changes.

This is a stability diagnostic, not a statistical guarantee. Five seeds are small, and the conditions remain hand-designed two-dimensional synthetic data.

## Interpretation rules

A wide threshold range indicates sensitivity to the sampled training set, but does not by itself prove poor prediction. Conversely, stable thresholds do not prove correct rejection. Read threshold spread together with known coverage, OOD acceptance, and selective accuracy.

The fixed-distance policy is a non-fitted reference. Local-density and prototype-margin thresholds are recalibrated from each training sample using training-only leave-one-out statistics. Do not interpret their quantiles as calibrated probabilities or guaranteed error bounds.

## Implementation

- `experiments/evaluate_rejection_stability.py`
- `tests/test_rejection_stability.py`
- CI evaluator and JSON artifact: `nca-2-0f-rejection-stability-results`
- Production `nca/concepts.py` remains unchanged.

## Limitations

No bootstrap confidence intervals, formal concentration bounds, real-world datasets, semantic observations, online recalibration, drift detection, or production UNKNOWN policy are implemented. Results cannot establish general OOD recognition or general intelligence.

## Learning-story seed

A child measures the same three groups of stones using a small, medium, and large sample. The ruler's estimated “normal range” moves when only a few stones are replaced. Another group has fewer stones, so its estimate may be less reliable. The lesson is to check not only where the boundary is, but how much it changes when the evidence changes.

Animation: show three sample trays; repeat the measurement after swapping a few stones; plot the estimated boundary moving; compare balanced and unbalanced trays; show a visitor whose accept/reject decision flips. Ask: “If a boundary changes when only a few examples change, should we trust it as a fixed rule?” The ruler and stones are teaching analogies, not literal NCA internals.

## Reproduce

```bash
python -m unittest tests.test_rejection_stability -v
python -m experiments.evaluate_rejection_stability
```
