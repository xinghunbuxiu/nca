# NCA-2.0m — Multi-view cluster-integrity diagnostics

## Question

Can a cluster formed from one observation view be audited using a second view to distinguish an observable internal split from insufficient or missing evidence—without claiming that the cluster is semantically pure?

## Protocol

- Five synthetic scenarios × eight deterministic seeds = 40 cases.
- The existing `ConceptLearner` receives only primary-view numeric observations.
- The secondary view is joined by observation ID and used only for an internal two-means split diagnostic.
- A deterministic farthest-pair initialized two-means procedure computes a silhouette score. Minimum support is 8; a split signal is reported at silhouette ≥ 0.55.
- Hidden labels are not used for fitting, clustering, or status assignment. They are revealed only after decisions to score whether a generated primary concept contains more than one synthetic source group.
- Production `nca/concepts.py` is unchanged.

## Status semantics

- `MULTIMODAL_SPLIT_SIGNAL`: the secondary observations inside this primary cluster have a detectable two-way geometric split. This is evidence to investigate, not proof of two semantic concepts.
- `NO_SPLIT_SIGNAL_NOT_PROOF`: this procedure did not detect a split. It does not certify purity or identity.
- `INSUFFICIENT_SUPPORT`: too few secondary observations for the configured diagnostic.
- `UNRESOLVED_MISSING_VIEW`: at least one member lacks its secondary observation.
- Unassigned primary observations remain separately reported and are not silently counted as a valid cluster.

## Scenarios

1. A single unimodal group.
2. Two hidden groups overlapping in the primary view but separated in the secondary view.
3. Two hidden groups with identical/overlapping secondary distributions (non-identifiability control).
4. A small cluster below the diagnostic support requirement.
5. A cluster with incomplete secondary-view coverage.

## Interpretation limits

This experiment tests a simple geometric diagnostic, not semantic concept understanding, causal discovery, or generalization to real-world multimodal data. A two-means split can over-segment skewed or elongated distributions; a low silhouette can hide a real mixture. The threshold is an evaluator setting, not a production calibration. Hidden labels are evaluation-only and cannot be used to tune per-case decisions. No automatic split, merge, or production learner change is authorized by this result.

## Run

`python -m unittest tests.test_multiview_cluster_integrity -v`

`python -m experiments.evaluate_multiview_cluster_integrity`


## Exact-head results

- Exact implementation HEAD: `efe6b677929914698705b532b60920f8057feffd`.
- Push CI Run #46839292279 and PR CI Run #46839317646 both completed successfully on that exact SHA. The full suite and the dedicated evaluator step passed; artifact ID `15584536158` was downloaded and parsed.
- 40 cases completed. Cluster statuses: `NO_SPLIT_SIGNAL_NOT_PROOF` 16, `MULTIMODAL_SPLIT_SIGNAL` 8, `INSUFFICIENT_SUPPORT` 8, and `UNRESOLVED_MISSING_VIEW` 8.
- The eight pure-unimodal cases produced zero false split signals. All eight mixed-primary/secondary-separated cases produced a split signal. None of the eight mixed-but-secondary-overlapping cases produced a split signal.
- Across the 32 evaluator-labeled mixed clusters, split-signal recall was 0.25. This aggregate includes eight low-support and eight missing-view cases, which correctly abstained rather than attempting a split.
- All six evaluator assertions passed: 5×8 case coverage, explicit status, low-support abstention, missing-view abstention, no positive identity status, and unchanged production learner.

## Interpretation

The diagnostic detects a strong secondary-view separation in this deliberately constructed scenario, but misses mixtures that are also overlapping in the secondary view. The zero false-split result is limited to eight synthetic pure cases and does not establish a generally calibrated false-positive rate. No split signal is not evidence of cluster purity. No automatic split/merge or production learner change is justified.
