# NCA-2.0e: rejection and UNKNOWN boundaries

## Research question

When should an unsupervised concept system refuse to assign an observation? A useful rejector must reduce confidently wrong assignments without obtaining a misleading score by rejecting every input.

This milestone is evaluator-only. The production `ConceptLearner` is unchanged.

## Competing policies

1. **Fixed distance:** accept the nearest learned prototype only when its Euclidean distance is at most 2.5. This is the existing fixed-radius style of boundary.
2. **Local density:** for each discovered concept, estimate the 95th percentile of training-only leave-one-out fifth-neighbor distances. Accept only when the query's fifth-neighbor distance to that candidate concept is within its estimated local radius.
3. **Uncertainty boundary:** estimate the 5th percentile of training-only leave-one-out absolute margins `second_nearest_prototype_distance - nearest_prototype_distance`. Accept only when the query's absolute margin is at least that threshold. This measures ambiguity between prototypes; it is not, by itself, an out-of-distribution detector.

All calibration uses only the unlabeled training observations and the learner's own discovered partition. Hidden group labels are not used for fitting or calibration. They are mapped to discovered concepts only after fitting, for evaluator scoring.

## Experimental design

- Five deterministic seeds: 17, 29, 43, 61, 79.
- 108 training observations per seed; three separated numeric groups.
- Six held-out scenarios: in-distribution, increased observation noise, directional far outliers, boundary overlap, group-specific drift, and a novel cluster.
- Each held-out scenario has 90 known-group observations. The two OOD scenarios add 24 observations without a known group label.
- The same trained concept partition and test observations are scored by all three policies.

## Metrics

- **Coverage:** fraction of all test observations receiving a concept assignment.
- **Known coverage:** fraction of known-group observations receiving an assignment.
- **Selective accuracy:** accuracy among accepted known-group observations.
- **False-confident rate (all):** wrong known assignments plus accepted OOD observations, divided by all test observations.
- **False-confident rate (accepted):** the same errors divided by all accepted observations.
- **OOD recall:** fraction of OOD observations rejected; undefined in scenarios without OOD examples.

These metrics must be read together. A policy that rejects everything has zero coverage and is not a useful solution. A policy that accepts everything may have high coverage but poor rejection behavior.

## Hypotheses to test, not assumptions

- A fixed radius may be simple and effective for a stationary, well-separated geometry, but its one global radius may not fit concepts with different local spreads.
- Local density may adapt to different training cluster spreads, but can accept a dense OOD region or reject valid observations after drift.
- A prototype margin may reject points close to a decision boundary, but can be confidently wrong for a distant point that lies clearly in one prototype's direction.
- Noise, overlap, and drift may change the coverage/error trade-off differently for each method.

No policy is declared the winner in advance. The evaluator asserts protocol integrity and non-collapse, not that a chosen policy achieves a preselected score.

## Implementation

- `experiments/evaluate_unknown_rejection.py`: deterministic dataset generation, training-only calibration, three rejectors, scoring, and JSON output.
- `tests/test_unknown_rejection.py`: mechanism and protocol tests.
- `docs/NCA_20E_UNKNOWN_REJECTION.md` and `docs/NCA_20E_UNKNOWN_REJECTION.zh-CN.md`: bilingual research notes.
- CI runs the evaluator and uploads `nca-2-0e-unknown-rejection-results`.
- Production `nca/concepts.py` is not modified.

## Limitations

- The experiment uses small, two-dimensional synthetic groups and a known Euclidean geometry.
- The training partition is produced by the existing complete-link learner; this study does not solve concept formation itself.
- The OOD cases are designed examples, not a representative model of real unknown data.
- The density and margin quantiles are heuristic calibration choices, not statistically guaranteed error bounds.
- The evaluator's synthetic group IDs are used only after fitting to score assignments; they are not learner inputs.
- No online drift detector, adaptation, language understanding, causal discovery, or general intelligence is demonstrated.

## Learning-story seed

A child learns three familiar neighborhoods from a map. A visitor arrives:
- the fixed-distance rule asks whether the visitor is too far from every neighborhood center;
- the local-density rule asks whether the visitor is in a region where training visitors were commonly seen;
- the boundary rule asks whether the visitor is clearly closer to one neighborhood than another.

A visitor can be far away but still clearly point toward one neighborhood. The boundary rule may be confident about which center is closer while still being wrong to claim the visitor belongs there.

**Animation frames:** show the three neighborhoods; draw a fixed circle; shade each neighborhood's locally crowded region; draw a dividing line between prototypes; place one visitor near the line and another very far along one direction; show that “closer to A” does not always mean “belongs to A.”

**Question:** If someone is clearly closer to one town than another, does that prove they live in the first town? No. Relative closeness and evidence of membership are different questions. This map is a teaching analogy, not a literal NCA mechanism.

## Reproduce

```bash
python -m unittest tests.test_unknown_rejection -v
python -m experiments.evaluate_unknown_rejection
```


## Measured outcomes — PR CI Run #340

The corrected evaluator passed all six protocol assertions on the validated implementation snapshot. Across five seeds:

| Held-out scenario | Policy | Mean coverage | Mean false-confident rate (all) | Mean selective accuracy / OOD recall |
|---|---|---:|---:|---:|
| In-distribution | Fixed distance | 100.0% | 0.0% | 100.0% accuracy |
| In-distribution | Local density | 94.9% | 0.0% | 100.0% accuracy |
| In-distribution | Absolute margin | 97.6% | 0.0% | 100.0% accuracy |
| Boundary overlap | Fixed distance | 97.8% | 3.56% | 96.38% accuracy |
| Boundary overlap | Local density | 26.4% | 0.0% | 100.0% accuracy |
| Boundary overlap | Absolute margin | 28.4% | 0.0% | 100.0% accuracy |
| Group drift | Fixed distance | 97.6% | 13.56% | 86.10% accuracy |
| Group drift | Local density | 55.6% | 0.0% | 100.0% accuracy |
| Group drift | Absolute margin | 62.0% | 0.0% | 100.0% accuracy |
| Far directional outliers | Fixed distance | 78.9% | 0.0% | 100.0% OOD recall |
| Far directional outliers | Local density | 74.9% | 0.0% | 100.0% OOD recall |
| Far directional outliers | Absolute margin | 98.1% | 21.05% | 0.0% OOD recall |

Interpretation:

- Fixed distance retains high coverage, but under overlap and group drift it makes some confident wrong assignments.
- Local density and absolute margin reduce those errors in these two scenarios, but reject many valid known observations; their selective accuracy is therefore not enough without coverage.
- The absolute margin has a clear adversarial failure: it accepts all 24/24 far directional OOD observations in every seed. The mean false-confident rate over all samples is 21.05%, and OOD recall is 0%. A large gap between two prototypes does not prove that a point belongs to either prototype.
- Fixed distance and local density reject all far directional OOD observations in this specific synthetic case. This does not prove they will reject arbitrary OOD data.
- No method is universally best. The best-looking trade-off depends on whether the environment is stationary, overlapping, drifting, or contains far unknown observations.

Validation: PR CI Run #340 succeeded on HEAD `b8e5984efa5fd8b66a0dd69b7bf30a67bcf0ad70`; 256/256 repository tests passed and all six NCA-2.0e evaluator assertions passed. Artifact `nca-2-0e-unknown-rejection-results`, ID `15505238116`. Subsequent documentation/handoff updates require a fresh final-HEAD CI run.
