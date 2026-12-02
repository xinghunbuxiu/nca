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
