# NCA-2.0o — Density-gap corroboration and split abstention

## Question

Can a simple density-gap signal reduce false split alerts from NCA-2.0m's two-means/silhouette diagnostic without silently converting uncertain cases into purity claims?

## Protocol

- Reuse the NCA-2.0n eight-scenario generator with a new deterministic seed set (71–78): 64 synthetic cases.
- Compare the NCA-2.0n baseline (silhouette ≥ 0.55) with a conservative corroboration rule.
- The corroboration score projects observations onto the line between the two-means centroids, measures the gap between the nearest projected points on opposite sides, and divides by the median within-cluster adjacent spacing.
- Fixed thresholds: silhouette 0.55 and projection-gap ratio 5.0.
- Statuses: `SPLIT_SIGNAL_CORROBORATED`, `WEAK_GAP_ABSTAIN`, and `NO_SPLIT_SIGNAL_NOT_PROOF`.
- Hidden labels are used only after decisions for scoring. Production `nca/concepts.py` is unchanged.

## Metrics

Compare baseline and corroborated false-split counts on pure cases, detection counts on mixed cases, and per-scenario abstentions. The corroborated rule is expected to be a subset of baseline split signals; it cannot create additional detections.

## Limits

This is a heuristic geometric filter, not a general density estimator or semantic concept test. Projection onto a centroid axis can miss curved, multi-lobed, or non-convex structure. The ratio depends on sample size and local spacing. New seeds reduce direct reuse of NCA-2.0n's evaluation cases but do not constitute real-world validation. No automatic split/merge or production integration.

## Run

`python -m unittest tests.test_density_aware_split_abstention -v`

`python -m experiments.evaluate_density_aware_split_abstention`


## Exact-head results

- Exact implementation HEAD `8cb60adf88b9d7098bbba5dd233508a4f2e559a0` passed Push Run #46843564285 and PR Run #46843586556. PR artifact `15585777877` was downloaded and parsed; all five evaluator assertions passed.
- 64 cases on new seeds 71–78. Baseline at silhouette 0.55: 10/24 pure false splits (41.7%) and 16/40 mixed detections (40.0%).
- With the fixed projection-gap ratio threshold 5.0: 6/24 pure false splits (25.0%) and 16/40 mixed detections (40.0%). Thus four baseline false split alerts were filtered without losing the 16 detections in this sample.
- Pure elongated: baseline 3/8, corroborated 0/8. Pure skewed: baseline 7/8, corroborated 6/8. Pure isotropic: 0/8 for both.
- Clear mixed: 8/8 retained; unequal-density mixed: 8/8 retained. Partial-overlap, irrelevant-dimension, and scale-imbalance mixtures remain 0/8 detected by the baseline and corroborated method.
- Mean gap ratios: clear mixed 55.61; unequal-density mixed 42.67; partial overlap 2.98; irrelevant dimensions 5.82; scale imbalance 2.16; pure elongated 2.96; pure skewed 13.84; pure isotropic 2.84.

## Interpretation

The gap filter reduced false split alerts by 40% relative to the baseline count (10 to 6) without reducing the baseline's 16 mixed detections on these new seeds. However, it did not solve skewed-unimodal false splits (6/8 remain) or recover mixtures that the baseline silhouette test already misses. The result is a useful but incomplete filter, not a general density estimator or semantic purity proof. No production integration or automatic split/merge is justified.
