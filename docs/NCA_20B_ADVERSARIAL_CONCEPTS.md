# NCA-2.0b — Adversarial evaluation of concept formation

## Research question

NCA-2.0a formed clean groups on deliberately separated, same-scale synthetic measurements. Does that result survive when the measurement geometry is made hostile?

This milestone is a boundary-finding experiment. It does not assume the learner should pass every case. A reproducible failure is useful evidence about what the current mechanism cannot do.

## Baseline under test

- Learner: deterministic complete-link agglomerative clustering.
- Distance: raw Euclidean distance.
- Threshold: 2.5.
- Minimum support: 3.
- No requested cluster count.
- No labels or semantic names are passed to the learner.
- The hidden group labels exist only in the evaluator.
- Three linkage baselines are compared: complete-link, single-link, and centroid-link.

The production learner remains unchanged in this milestone. Training-only z-score normalization is evaluated as a preprocessing comparator, not silently added to the cognitive core.

## Adversarial scenarios

1. **Scale change:** multiply one measurement channel by 1,000. Compare raw Euclidean distances with z-score normalization whose means and scales are computed from training observations only.
2. **Irrelevant dimensions:** append eight independent noise dimensions with standard deviation 4.0. This tests whether irrelevant channels overwhelm useful measurements.
3. **Overlapping groups:** place three latent group centers close together and increase observation noise. Measure false merges and missed same-group pairs.
4. **Noise sweep:** repeat the same geometry at sigma 0.2, 0.4, 0.7, 1.0, and 1.4.
5. **Distribution shift:** move one group's center after training and measure prediction coverage, correctness, UNKNOWN, and AMBIGUOUS outcomes.
6. **Missing measurements:** verify that non-finite values are rejected explicitly. No imputation or missing-dimension distance is claimed.
7. **Linkage comparison:** compare complete-link, single-link, and centroid-link on identical base observations.

Unassigned training observations count as singleton predictions in pairwise metrics; they are not silently dropped from recall. Outlier labels are excluded from group pairwise scores and should be reported separately.

## What this experiment is designed to reveal

- Raw Euclidean distance is unit-sensitive. A channel with a much larger numeric scale can dominate all other dimensions.
- Standardization can repair a unit mismatch when training data provides a meaningful scale estimate, but it does not identify irrelevant features or solve overlapping distributions.
- Irrelevant dimensions can overwhelm signal even when the learner is not given labels.
- Overlap creates an unavoidable precision/recall trade-off for a fixed threshold.
- A batch model trained on one distribution may reject shifted observations rather than adapt.
- Rejecting missing values is safer than silently treating them as zero, but it is not missing-data capability.

## Validation policy

The evaluator has assertions about expected boundary behavior, not an expectation that every scenario succeeds. It checks that:
- the unmodified control remains strong;
- raw scale change degrades grouping;
- training-only normalization recovers the scale-change case on this dataset;
- irrelevant dimensions expose a weakness;
- overlap is not reported as perfect recovery;
- missing values are rejected;
- distribution shift reduces coverage;
- all linkage baselines are reported.

The exact numerical results are emitted to `experiments/results/nca_2_0b_adversarial_concepts.json`. Do not generalize these synthetic results to natural-language concepts or arbitrary real-world data.


## Verified results

- PR CI Run #232 and push CI Run #231 succeeded on implementation HEAD `72b72a314acfd4c78eb16873e753ad5d32bfac8d`.
- All 240 repository unit tests passed; the NCA-2.0b evaluator passed all 8 assertions.
- Artifact: `nca-2-0b-adversarial-concepts-results`, ID `15495641487`.

| Scenario | Observed result |
|---|---|
| Base control, 54 training observations | 4 concepts; pairwise precision 1.000, recall 0.878; 30/30 held-out correct |
| One channel multiplied by 1,000, raw distance | 0 concepts; pairwise recall 0; 30/30 held-out UNKNOWN |
| Same scale attack, training-only z-score | 5 concepts; pairwise precision 1.000, recall 0.684; held-out 30/30 correct, coverage 1.0 |
| Eight irrelevant noise dimensions | 0 concepts; all 54 observations unassigned |
| Overlapping groups, sigma 0.9 | 9 concepts; precision 0.671, recall 0.231 |
| Distribution shift in one group | held-out coverage fell from 1.0 to 0.667; 10/30 returned UNKNOWN |
| Missing measurement | rejected explicitly as non-finite; no imputation |
| Linkage comparison on base control | single-link and centroid-link each recovered 3 groups at precision/recall 1.0/1.0; complete-link produced 4 groups at 1.0/0.878 |

Noise sweep at sigma 0.2/0.4 remained precision/recall 1.0/1.0. At sigma 0.7 recall fell to 0.301; at 1.0 to 0.120; at 1.4 to 0.065. Precision stayed 1.0 because the complete-link method preferred splitting or rejecting observations over merging dissimilar points.

Important nuance: z-score normalization restored held-out assignment in the scale attack, but did not restore a perfect training partition (recall 0.684 and five concepts). This is not a complete solution. It only repairs the unit mismatch in this specific controlled dataset.

The comparison also shows that complete-link is conservative: it avoids false merges here but splits a true group. Single-link and centroid-link perform better on this particular clean control, but can have different failure modes on chained or overlapping data. No linkage method is universally best from this one test.

## Known limitations and next decisions

- Z-score scaling uses all training observations without labels. It is a generic unsupervised transform, not feature relevance learning.
- If an irrelevant channel has high variance, standardization may give it equal influence rather than suppress it.
- Missing-value handling remains unsupported; this experiment only verifies explicit rejection.
- No online adaptation, concept lifecycle, feature selection, uncertainty calibration, or relation graph is added.
- Complete-link remains cubic in the worst case and bounded by the learner's observation cap.
- A passing evaluator does not establish semantic understanding, causality, or general intelligence.

NCA-2.0c should be chosen from the measured failure profile. Likely candidates are robust scale estimation, explicit feature relevance estimation with leakage-safe evaluation, missingness-aware distance, or density-based grouping. Do not add all of them at once.

## Reproduce

```bash
python -m unittest tests.test_concept_robustness -v
python -m experiments.evaluate_concept_robustness
```

## Learning-story seed

A child sorts mystery blocks by measurements. At first, every ruler uses the same units. Then one ruler is secretly changed from centimeters to millimeters, and its numbers become 1,000 times larger. The child discovers that this ruler now dominates the sorting, even though the blocks did not change. The child tries a fair rescaling based only on the training pile. Then someone adds eight noisy measuring dials, and the child learns that rescaling alone cannot tell useful measurements from irrelevant ones.

Animation:
1. Show three clean groups of unlabeled blocks.
2. Stretch one measurement dial by 1,000x; the groups become scrambled.
3. Rescale using the training pile and show the grouping recover.
4. Add eight noisy dials; grouping degrades again.
5. Bring groups closer and add noise; display uncertainty instead of pretending certainty.
6. Move one group after training; show the old model returning UNKNOWN for shifted blocks.

Question: Does making every ruler use a similar numeric range prove every ruler is useful? No. Scale normalization fixes units, not meaning or relevance. The block story is a teaching analogy, not the clustering implementation.
