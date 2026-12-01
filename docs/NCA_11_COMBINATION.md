# NCA-1.1: Bounded Combination Rules

## Research question

Can the single NCA core learn a small conjunction of supplied features when
individual features are ambiguous, and abstain when a required feature is
missing?

## Mechanism

`CombinationRuleLearner` enumerates feature combinations of sizes 1 through
`max_features` (default 2). For each combination and label it counts examples
containing every feature, then retains candidates meeting minimum support and
precision thresholds. Prediction activates every retained rule whose complete
feature set is present. No matching rule yields `UNKNOWN`; rules supporting
different labels yield `CONFLICT`.

The learner is deliberately bounded because exhaustive combination count grows
quickly with feature vocabulary size. The implementation is a transparent
baseline, not an optimized large-scale learner.

## Synthetic experiment

Six labeled examples contain:
- three animal examples with `backbone` and `warm_blooded`;
- three plant examples with `cell_wall` and `chlorophyll`;
- all six share `shared_marker`.

With minimum support 2, precision 0.8, and maximum combination size 2:
- `backbone + warm_blooded -> animal` is retained;
- `cell_wall + chlorophyll -> plant` is retained;
- `shared_marker` alone is rejected because it occurs in both classes;
- an unseen whale-like example with both animal features is predicted animal;
- an example with only `backbone` is UNKNOWN.

This tests the mechanics of conjunction learning on a tiny synthetic dataset.
It does not establish biological knowledge, real-world generalization, or
language understanding.

## Evaluation discipline

The dataset supplies both features and labels. A feature is not automatically
a meaningful concept, and a conjunction is not a causal explanation. Future
work should compare held-out performance, feature noise, missing values,
vocabulary growth, runtime, and memory against the NCA-0.9 single-feature
baseline using controlled train/test splits.

## Limits

- No feature extraction from raw text.
- No feature weighting, probabilistic calibration, or causal inference.
- No incremental revision integration yet; this milestone is batch learning.
- All matching rules contribute to prediction; contradictory labels produce
  `CONFLICT` rather than a guessed winner.
- Combination enumeration is combinatorial and must remain bounded.
