# NCA-2.0c — Unsupervised Feature Relevance and Measurement Geometry

## Research question

NCA-2.0b showed that scaling does not identify useful dimensions. This stage asks which unsupervised preprocessing baselines improve measurement geometry without exposing hidden group labels, and which relevance questions are not identifiable from unlabeled marginal statistics alone.

The production `ConceptLearner` remains unchanged. This milestone adds evaluator-only preprocessing and feature-filtering baselines.

## Methods

- Raw numeric measurements.
- Training-only z-score using training means and standard deviations.
- Training-only robust scaling using training medians and MAD/IQR fallback.
- Correlation redundancy filter: fit on training observations only; when absolute Pearson correlation crosses a threshold, retain the earlier dimension. This detects near-duplicates, not independent noise.
- Highest-variance top-3 as a counterexample to “high variance means useful.”
- Lowest-variance top-3 as a counterexample to “low variance means useless.”

The deterministic split keeps every hidden group represented in both train and held-out partitions. All transform parameters and selected dimensions are fitted from training observations only. Held-out labels are used only by the evaluator to score the result.

## Synthetic scenarios

1. Signal plus high-variance independent noise, including a near-duplicate signal channel.
2. A low-variance informative channel as the only signal.
3. High-variance irrelevant channels alongside low-variance signal.
4. Correlated redundant measurements.

## Metric

Held-out pairwise distance AUC: the probability that a randomly selected same-group pair is closer than a randomly selected different-group pair (ties count as one half). 1.0 means perfect ordering on this held-out synthetic sample; 0.5 means no ranking information; below 0.5 means reversed ordering.

This measures geometry ranking, not clustering accuracy, semantic understanding, or real-world feature value.


## Initial measured results (fixed seed)

The evaluator generated 72 observations total and split them with a fixed seed into 50 training and 22 held-out observations, with all three hidden groups represented in both partitions. Held-out pairwise distance AUC:

| Scenario | Raw | Z-score | Robust | Correlation prune | Highest variance top-3 | Lowest variance top-3 |
|---|---:|---:|---:|---:|---:|---:|
| Signal + six high-variance noise dimensions + one duplicate | 0.470 | 0.733 | 1.000 | 1.000 | 0.448 | 1.000 |
| Low-variance signal only | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| High-variance noise plus low-variance signal | 0.568 | 0.725 | 1.000 | 1.000 | 0.626 | 1.000 |
| Correlated redundant measurements | 1.000 | 0.999 | 1.000 | 1.000 | 1.000 | 0.903 |

- Robust scaling improved distance ranking on these fixed synthetic scenarios. This is an observation about this generator, not a universal guarantee.
- Highest-variance top-3 selected noise in the high-variance-noise scenarios and scored materially worse than lowest-variance top-3.
- Lowest-variance top-3 also is not a universal rule; in the low-variance-only case there is only one dimension to retain.
- Correlation pruning reduced the redundant scenario from five dimensions to three while retaining held-out AUC 1.0. It did not remove independent noise and is not general feature-relevance discovery.
- Z-score normalizes both signal and noise; standardization alone does not automatically denoise.

The CI evaluator now asserts the intended boundaries: preprocessing does not receive labels, robust scaling beats raw geometry in the signal/noise scenario, low-variance signal survives, high-variance selection is not treated as relevance, and redundancy pruning reduces duplicate dimensions without materially damaging held-out geometry.

These are single-seed, project-authored synthetic results. Multi-seed, heavy-tailed noise, extreme outliers, correlated noise, and distribution-shift tests remain necessary.

## Epistemic boundaries

- Z-score and robust scaling adjust scale; they do not infer relevance.
- A low-variance dimension may contain the only useful signal; a high-variance dimension may be noise.
- Correlation pruning can reduce redundant weighting but cannot decide whether an independent channel is independent signal or independent noise.
- Without additional structural assumptions, supervision, or interventions, task relevance is generally not identifiable from unlabeled observations alone. The evaluator must preserve this limitation rather than invent a relevance score.
- All results use project-authored synthetic data and do not establish universal real-world performance.

## Reproduce

```bash
python -m unittest tests.test_feature_relevance -v
python -m experiments.evaluate_feature_relevance
```

JSON: `experiments/results/nca_2_0c_feature_relevance.json`; CI artifact: `nca-2-0c-feature-relevance-results`.

## Learning-story seed

A child has several measuring instruments. One quiet instrument changes only a little but reliably distinguishes three kinds of blocks. Another instrument jumps wildly at random. Two other instruments almost always report the same number. The child learns that loud readings are not necessarily useful, quiet readings are not necessarily useless, and duplicate instruments do not provide two independent pieces of evidence.

Animation:
1. Show unlabeled blocks and several measuring instruments.
2. Show the low-variance instrument tracking the block groups.
3. Show the high-variance noise instrument jumping without tracking groups.
4. Show two redundant instruments reporting nearly identical readings.
5. Demonstrate how variance-only selection can both select noise and discard signal.
6. End with an “insufficient information” card: the system cannot magically know whether an independent channel is signal or noise.

Question: Is the instrument with the largest numeric changes always the most useful? No. The blocks and instruments are a teaching analogy, not NCA's internal cognitive structure.
