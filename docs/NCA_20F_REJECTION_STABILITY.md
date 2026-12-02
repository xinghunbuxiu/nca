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


## Measured results — first validated run

- Exact tested HEAD: `364fac21f245aa4797ddd64d36b898378792f635`.
- PR CI Run #364 succeeded: 259/259 repository tests; NCA-2.0f evaluator passed 5/5 protocol assertions.
- Artifact: `nca-2-0f-rejection-stability-results`, ID `15559854556`.

Mean calibration thresholds and their across-seed max-minus-min ranges (five seeds):

| Training condition | Local-density threshold mean (range) | Prototype-margin threshold mean (range) |
|---|---:|---:|
| Small balanced (12/group) | 0.780 (0.178) | 3.447 (0.643) |
| Medium balanced (24/group) | 0.615 (0.142) | 3.564 (0.423) |
| Large balanced (36/group) | 0.574 (0.134) | 3.576 (0.215) |
| Medium noisy (sigma 0.70) | 1.089 (0.260) | 0.125 (0.219) |
| Imbalanced (36/18/9) | 0.712 (0.105) | 3.529 (0.183) |

Mean known-sample coverage / OOD acceptance rate:

| Condition | Fixed distance | Local density | Prototype margin |
|---|---:|---:|---:|
| Small balanced | 100.0% / 0% | 90.4% / 0% | 96.7% / 100% |
| Medium balanced | 100.0% / 0% | 93.8% / 0% | 97.3% / 100% |
| Large balanced | 100.0% / 0% | 96.4% / 0% | 96.2% / 100% |
| Medium noisy | 100.0% / 0% | 92.0% / 0% | 91.6% / 100% |
| Imbalanced | 100.0% / 0% | 93.3% / 0% | 97.6% / 100% |

Interpretation:
- The fixed-distance reference has zero threshold variation by construction; that is not evidence that a learned boundary is stable.
- Local-density thresholds vary across seeds and increase under higher training noise. Their known coverage remains below 100%, while this one directional OOD set is rejected in all five conditions.
- The absolute prototype-margin threshold collapses from roughly 3.56 in medium clean data to 0.125 under higher training noise. Despite high known coverage, it accepts all directional OOD points in every condition. This repeats the NCA-2.0e warning: a large relative/absolute gap between known prototypes does not prove membership.
- Small-sample prototype-margin spread is larger than the large-sample spread in this experiment, but five seeds are insufficient for a general sample-complexity claim.
- The imbalanced condition does not isolate imbalance as a causal factor; it is one synthetic condition, not a controlled estimate of an imbalance effect.

## First failure and correction — PR Run #362

The first full run failed one new test because the local-density calibration helper requires more than five observations per discovered concept, while the learner can legitimately produce a concept with only four or five members. The other 258 tests passed.

Correction: concepts with insufficient support are excluded from density-threshold fitting. If the nearest concept has no valid density calibration, the density policy returns an explicit rejection reason `insufficient_density_calibration_support`. It does not invent a fallback threshold. Summary code also accepts missing threshold values. The production concept learner remains unchanged.

The failed Run #362 is retained: https://github.com/xinghunbuxiu/nca/actions/runs/46789226349.
