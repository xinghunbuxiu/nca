# NCA-2.0d: Multi-seed feature-geometry robustness

## Research question

NCA-2.0c observed strong held-out distance AUC for robust scaling under one fixed seed. This phase tests whether that observation survives independent seeds, heavy-tailed noise, extreme outliers, correlated noise, high-dimensional irrelevant features, and distribution shift.

This phase adds only an evaluator and stress experiments. The production `ConceptLearner` remains unchanged.

## Protocol

- Fixed seeds: 13, 23, 41, 59, and 71.
- Six scenarios × five seeds = 30 evaluations.
- Each run has 108 training and 108 held-out observations, with 36 observations per hidden group in each partition.
- Compare raw Euclidean, training-only z-score, and training-only median/MAD robust scaling.
- Scalers are fitted only on training observations. Hidden labels never enter preprocessing.
- Held-out labels are used only for pairwise distance AUC: the probability that a same-group pair is closer than a different-group pair; ties receive 0.5.
- Correlated noise uses a shared latent variable plus small independent noise.
- Heavy-tailed noise uses Student-t with 3 degrees of freedom.
- Outlier contamination injects magnitude-80 values with 3.5% probability per noise coordinate.
- The high-dimensional scenario has 30 dimensions, only the first two of which carry group signal.
- In the drift scenario, only the held-out partition changes: group 0 shifts 1.8 units along x toward group 1.

## Measured results

Median held-out AUC across five seeds (this is not clustering accuracy):

| Scenario | Raw | Z-score | Robust |
|---|---:|---:|---:|
| Gaussian baseline | 0.5830 | 0.6821 | 0.9888 |
| Student-t heavy-tailed noise | 0.5304 | 0.6667 | 0.8732 |
| Extreme outlier contamination | 0.5254 | 0.6574 | 0.6616 |
| Correlated noise | 0.5700 | 0.6316 | 0.8816 |
| 30-dimensional noisy data | 0.5465 | 0.6110 | 0.9472 |
| Held-out distribution drift | 0.5721 | 0.6561 | 0.9158 |

Additional observations:

- Under outlier contamination, robust scaling mean AUC is 0.6446, below z-score at 0.6521. Its median is slightly higher, but its mean is lower: robust scaling is not universally best.
- Under drift, robust median AUC falls from 0.9888 on the stationary baseline to 0.9158, a drop of about 0.073. The current system neither detects nor adapts to drift; the experiment only measures geometric degradation.
- Robust scaling's median remains well above raw and z-score under heavy-tailed and correlated noise, for these synthetic distributions only.
- The 30-dimensional median is 0.9472; this does not establish performance at still larger dimensions.

## Interpretation and decisions

1. The directional NCA-2.0c observation receives support across multiple seeds and several noise scenarios, but this is not a robustness guarantee.
2. Robust scaling changes per-dimension scale; it does not identify task relevance and can lose to another method under outlier contamination.
3. Without additional assumptions, labels, or interventions, independent noise and independent useful signal can remain unidentifiable.
4. Irrelevant dimensions accumulate in Euclidean distance. Scaling alone is not feature selection.
5. Distribution shift needs separate detection, rejection, or adaptation research. This evaluator does not provide drift detection.

## Failures and corrections

- Early CI workflow edits included literal escaped line breaks, which malformed YAML step formatting; the workflow was repaired and re-triggered.
- Run #282 failed because the new sorted AUC scorer called `bisect_left` without importing it, causing a NameError. The `bisect_left` / `bisect_right` imports were added before rerunning.
- The sorted AUC scorer sorts different-group distances and uses binary search, preserving the 0.5 tie rule while avoiding expensive nested pair comparisons across multi-seed runs.
- Failed runs remain in Actions history.

## Limitations

- Five fixed seeds are still a small synthetic experiment and do not represent real-world data distributions.
- Six scenarios are authored stress models. Noise magnitude, correlation structure, outlier probability, and drift magnitude are chosen research parameters.
- No confidence intervals or significance tests are provided; mean, median, and range are descriptive statistics only.
- Pairwise AUC measures distance-geometry ranking, not concept clustering accuracy, semantic understanding, or real-world task value.
- No online drift detection, automatic recovery, dynamic feature selection, or adaptation is implemented.
- Production `ConceptLearner` remains unchanged.

## Learning story for children

A child sorts blocks and repeats the experiment on five different days. Then the measuring devices encounter long-tailed noise, occasional extreme readings, several devices shaken by the same wind, thirty measuring dimensions, and a changed environment. The child learns that a method can work well on many days and still lose to another method in a special situation; when the environment changes, yesterday's method may no longer be reliable.

Animation storyboard:
1. Five dated experiment cards show repeated trials.
2. Heavy-tailed noise appears as occasional very strong gusts.
3. An outlier appears as a meter suddenly going off-scale.
4. Correlated noise appears as several meters shaken by the same wind.
5. A wall of thirty meters shows that only two track the block groups.
6. Change the measurement pattern; the old model's score falls and a “recheck needed” sign appears.

Question: If a method performs well on most of five trials, does that mean it is best in every environment? No. We have only tested the environments represented in the experiment. Meters and blocks are teaching analogies, not NCA's internal mechanism.

## Reproduction

```bash
python -m unittest tests.test_feature_robustness -v
python -m experiments.evaluate_feature_robustness
```

Result file: `experiments/results/nca_2_0d_feature_robustness.json`.
